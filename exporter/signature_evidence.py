"""Map API observations without treating approval comments as validated signatures."""
import re
from html.parser import HTMLParser


class PlainText(HTMLParser):
    def __init__(self):
        super().__init__()
        self.parts = []

    def handle_data(self, data):
        self.parts.append(data)


def text_value(value):
    if not isinstance(value, dict):
        return str(value or '')
    content = value.get('value', '')
    if value.get('type') != 'text/html':
        return content
    parser = PlainText()
    parser.feed(content)
    return ' '.join(' '.join(parser.parts).split())


def related_id(row, name):
    return (row.get('relationships', {}).get(name, {}).get('data') or {}).get('id')


def signature_evidence(project, item, approvals, comments, approval_complete, comments_complete, retrieved_at):
    """Verified means observed in an API response; it does not attest signature validity."""
    prefix = f'{project}/{item}/'
    evidence = {
        'extractionStatus': 'complete_for_queried_resources' if approval_complete and comments_complete else 'partial',
        'verificationMeaning': 'Verified observations are fields returned by the authenticated Polarion API. They do not verify signer authentication, signing time, or signature validity.',
        'workItem': f'{project}/{item}', 'retrievedAt': retrieved_at,
        'approvalRetrieval': 'success' if approval_complete else 'partial_or_unavailable',
        'commentRetrieval': 'success' if comments_complete else 'partial_or_unavailable',
        'approvalRecords': [], 'eSignComments': [], 'correlations': [],
        'workflowSignatureExtraction': {
            'status': 'unsupported_for_work_item_in_installed_sdk',
            'basis': 'Installed IWorkflowObject.getWorkflowSignatures() documentation identifies IWorkItem as unsupported; installed REST/SOAP interfaces expose no dedicated signature retrieval operation.',
            'workflowTransition': None, 'signedRevision': None,
        },
        'signatureValidation': {
            'status': 'unknown', 'signerAuthentication': 'unknown',
            'cryptographicSignatureValidity': 'unknown', 'signingTime': None,
            'signedContentBinding': 'unknown', 'approvalTransitionTime': None,
        },
        'limitations': [
            'Comment matching is heuristic; title/body text is a source claim, not proof of an electronic signature.',
            'A comment author is not automatically a verified signer; equal author and approver IDs establish only an identifier match.',
            'Comment creation time is preserved as source metadata and is not substituted for signing or approval time.',
            'Current API responses may include imported demo records and do not reconstruct the original signing audit trail.',
            'Complete extraction refers to the returned approval/comment pages under the token user visibility, not complete signature evidence.',
        ],
    }
    for row in approvals:
        if not row.get('id', '').startswith(prefix):
            raise ValueError('Approval resource does not belong to the requested work item')
        if row.get('meta', {}).get('errors'):
            continue
        evidence['approvalRecords'].append({
            'sourceResourceId': row['id'], 'sourceApi': 'REST approvals',
            'observationStatus': 'verified_api_observation',
            'approver': related_id(row, 'user'), 'state': row.get('attributes', {}).get('status'),
            'approvalChangeTime': None, 'signatureValidity': 'unknown', 'sourceResource': row,
        })
    for row in comments:
        if not row.get('id', '').startswith(prefix):
            raise ValueError('Comment resource does not belong to the requested work item')
        if row.get('meta', {}).get('errors'):
            continue
        attrs = row.get('attributes', {})
        title, body = attrs.get('title', ''), text_value(attrs.get('text'))
        searchable = (title + ' ' + body).lower().replace('\u2011', '-').replace('\u2010', '-')
        if not re.search(r'\be[ -]?sign(?:ed|ature)?\b|\belectronic signature\b|\bapproval verdict\s*:', searchable):
            continue
        evidence['eSignComments'].append({
            'sourceResourceId': row['id'], 'sourceApi': 'REST comments',
            'observationStatus': 'verified_api_observation', 'selectionMethod': 'title_or_body_text_heuristic',
            'sourceTitle': title, 'sourceText': attrs.get('text'), 'sourceTextPlain': body,
            'sourceCommentAuthor': related_id(row, 'author'),
            'sourceCommentCreatedAt': attrs.get('created'),
            'commentCreatedAtMeaning': 'Timestamp recorded on the source comment; not verified signing or approval time.',
            'claimedSigningEvent': 'unverified_source_comment_claim',
            'verifiedSigner': None, 'verifiedSigningTime': None, 'signatureValidity': 'unknown',
            'sourceResource': row,
        })
    for approval in evidence['approvalRecords']:
        for comment in evidence['eSignComments']:
            if approval['approver'] and approval['approver'] == comment['sourceCommentAuthor']:
                evidence['correlations'].append({
                    'approvalResourceId': approval['sourceResourceId'], 'commentResourceId': comment['sourceResourceId'],
                    'accountId': approval['approver'], 'sameAccountId': True,
                    'meaning': 'Observed identifier equality only; causal relationship and signer authentication remain unknown.',
                })
    evidence['eSignCommentDiscovery'] = ('found' if evidence['eSignComments'] else
                                         'none_returned' if comments_complete else 'unknown')
    return evidence
