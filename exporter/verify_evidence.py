"""Verify a complete evidence directory, or only a version 0.3 payload digest."""
import argparse
import json
from pathlib import Path
import sys

from polarion_export import verify_single_evidence
from package_integrity import verify_package


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence_file', type=Path)
    args = parser.parse_args()
    try:
        if args.evidence_file.is_dir():
            verify_package(args.evidence_file)
            print('Package completion, component digests, and payload digest verified. Evidence coverage may still be partial.')
            return 0
        bundle = json.loads(args.evidence_file.read_text(encoding='utf-8-sig'))
        integrity = bundle['integrity']
        if integrity.get('algorithm') != 'SHA-256' or integrity.get('scope') != 'payload':
            raise ValueError('Unsupported integrity algorithm or scope')
        verify_single_evidence(bundle)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print('Verification failed: '+str(exc), file=sys.stderr)
        return 1
    print('Payload digest verified; package completion was not checked. This does not establish authenticity, evidence completeness, or signature validity.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
