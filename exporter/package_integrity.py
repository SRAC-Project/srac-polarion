"""Crash-safe package publication and explicit completion verification."""
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import uuid

FILES = {'evidence-record.json','coverage-report.json','provenance-report.json',
         'raw-responses.json','consolidated-evidence.json'}
STATUS = 'EXPORT_STATUS.json'


def canonical(payload):
    return json.dumps(payload, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')


def verify_payload(bundle):
    if bundle.get('integrity', {}).get('algorithm') != 'SHA-256' or bundle['integrity'].get('scope') != 'payload':
        raise ValueError('Unsupported payload integrity algorithm or scope')
    payload = bundle['payload']
    if payload.get('format') != 'srac-polarion-consolidated-evidence' or payload.get('formatVersion') != '0.3':
        raise ValueError('Unsupported evidence format or version')
    if hashlib.sha256(canonical(payload)).hexdigest() != bundle['integrity']['sha256']:
        raise ValueError('Consolidated evidence payload digest mismatch')


def _write_bytes(path, data):
    with path.open('xb') as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())


def json_bytes(obj):
    return (json.dumps(obj, indent=2, ensure_ascii=False)+'\n').encode('utf-8')


def verify_package(directory):
    directory=Path(directory)
    if directory.name.endswith('.incomplete'):
        raise ValueError('Staging directory is not a published complete package')
    return _verify_contents(directory)


def _verify_contents(directory):
    try:
        marker=json.loads((directory/STATUS).read_text(encoding='utf-8'))
        if marker.get('status') != 'complete' or marker.get('completionProtocol') != '1':
            raise ValueError('Export is not marked complete')
        manifest_bytes=(directory/'sha256-manifest.json').read_bytes()
        if hashlib.sha256(manifest_bytes).hexdigest() != marker.get('manifestSha256'):
            raise ValueError('Completion marker/manifest digest mismatch')
        manifest=json.loads(manifest_bytes)
        if set(manifest) != FILES:
            raise ValueError('Output manifest does not contain exactly the required evidence files')
        for name, expected in manifest.items():
            if hashlib.sha256((directory/name).read_bytes()).hexdigest() != expected:
                raise ValueError('Output file digest mismatch: '+name)
        bundle=json.loads((directory/'consolidated-evidence.json').read_text(encoding='utf-8'))
        verify_payload(bundle)
        # The bundle and separate views must represent the same extraction.
        for key,name in [('evidenceRecord','evidence-record.json'),('coverageReport','coverage-report.json'),
                         ('provenance','provenance-report.json'),('restResponses','raw-responses.json')]:
            if bundle['payload'][key] != json.loads((directory/name).read_text(encoding='utf-8')):
                raise ValueError('Consolidated and component views differ: '+name)
        return marker
    except (OSError, KeyError, TypeError, json.JSONDecodeError) as exc:
        raise ValueError('Package completion cannot be verified: '+str(exc)) from None


def publish_package(directory, payloads):
    directory=Path(directory)
    if directory.exists():
        raise FileExistsError('Output directory already exists')
    if set(payloads) != FILES:
        raise ValueError('Wrong evidence file set')
    directory.parent.mkdir(parents=True,exist_ok=True)
    stage=directory.parent/('.'+directory.name+'.'+uuid.uuid4().hex+'.incomplete')
    stage.mkdir()
    started=datetime.now(timezone.utc).isoformat()
    _write_bytes(stage/STATUS,json_bytes({'completionProtocol':'1','status':'in_progress','startedAt':started}))
    hashes={}
    for name,payload in payloads.items():
        data=json_bytes(payload)
        _write_bytes(stage/name,data)
        hashes[name]=hashlib.sha256(data).hexdigest()
    manifest_bytes=json_bytes(hashes)
    _write_bytes(stage/'sha256-manifest.json',manifest_bytes)
    verify_payload(json.loads((stage/'consolidated-evidence.json').read_text(encoding='utf-8')))
    marker={'completionProtocol':'1','status':'complete','startedAt':started,
            'completedAt':datetime.now(timezone.utc).isoformat(),
            'manifestSha256':hashlib.sha256(manifest_bytes).hexdigest(),
            'meaning':'Package creation finished and digests verified; evidence coverage may still be partial. Not a signature or certification.'}
    _write_bytes(stage/'EXPORT_STATUS.complete.tmp',json_bytes(marker))
    os.replace(stage/'EXPORT_STATUS.complete.tmp',stage/STATUS)
    if directory.exists():
        raise FileExistsError('Output directory appeared during export; staging evidence retained')
    # A same-filesystem rename publishes the complete directory. Interrupted writes
    # leave only a conspicuously named staging directory with no usable final path.
    _verify_contents(stage)
    os.rename(stage,directory)
    verify_package(directory)
