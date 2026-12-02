"""Verify a version 0.3 consolidated evidence payload digest."""
import argparse
import json
from pathlib import Path
import sys

from polarion_export import verify_single_evidence


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('evidence_file', type=Path)
    args = parser.parse_args()
    try:
        bundle = json.loads(args.evidence_file.read_text(encoding='utf-8-sig'))
        integrity = bundle['integrity']
        if integrity.get('algorithm') != 'SHA-256' or integrity.get('scope') != 'payload':
            raise ValueError('Unsupported integrity algorithm or scope')
        verify_single_evidence(bundle)
    except (OSError, KeyError, TypeError, ValueError) as exc:
        print('Verification failed: '+str(exc), file=sys.stderr)
        return 1
    print('Payload digest verified. This does not establish authenticity, completeness, or signature validity.')
    return 0


if __name__ == '__main__':
    sys.exit(main())
