"""What a project's stated licence means for a build page that credits it.

licence_info('GPL v3') -> {'name': 'GPL v3', 'url': 'https://www.gnu.org/licenses/gpl-3.0.html', 'share_alike': True, 'non_commercial': False,
                           'open': True}

'open' is True when the licence lets this page show a simplified copy of the author's shapes (it allows sharing changed copies).
'share_alike' is True when anything made from the design must be shared under the same licence.
Used by the Mechanics page (build_source_mech.py) and the Start tab credit (make_hub.py), so both say the same thing.
"""
import re

# (pattern on the lower-cased name, canonical url or a function of the match, share_alike, non_commercial, open)
_CC = 'https://creativecommons.org/licenses/%s/%s/'
TABLE = [
    (r'^(cc0|cc ?zero)', lambda m: 'https://creativecommons.org/publicdomain/zero/1.0/', False, False, True),
    (r'^public domain$', lambda m: 'https://creativecommons.org/publicdomain/mark/1.0/', False, False, True),
    (r'^(the )?unlicen[cs]e$', lambda m: 'https://unlicense.org/', False, False, True),
    (r'^cc[ -]by[ -](nc[ -])?nd', None, False, None, False),
    (r'^cc[ -]by[ -]nc[ -]sa(?:[ -]?([0-9.]+))?', lambda m: _CC % ('by-nc-sa', m.group(1) or '4.0'), True, True, True),
    (r'^cc[ -]by[ -]nc(?:[ -]?([0-9.]+))?', lambda m: _CC % ('by-nc', m.group(1) or '4.0'), False, True, True),
    (r'^cc[ -]by[ -]sa(?:[ -]?([0-9.]+))?', lambda m: _CC % ('by-sa', m.group(1) or '4.0'), True, False, True),
    (r'^cc[ -]by(?:[ -]?([0-9.]+))?$', lambda m: _CC % ('by', m.group(1) or '4.0'), False, False, True),
    (r'^mit', lambda m: 'https://opensource.org/license/mit', False, False, True),
    (r'^apache', lambda m: 'https://www.apache.org/licenses/LICENSE-2.0', False, False, True),
    (r'^bsd[ -]?2', lambda m: 'https://opensource.org/license/bsd-2-clause', False, False, True),
    (r'^bsd', lambda m: 'https://opensource.org/license/bsd-3-clause', False, False, True),
    (r'^lgpl[ -]?v?2', lambda m: 'https://www.gnu.org/licenses/old-licenses/lgpl-2.1.html', True, False, True),
    (r'^lgpl', lambda m: 'https://www.gnu.org/licenses/lgpl-3.0.html', True, False, True),
    (r'^gpl[ -]?v?2', lambda m: 'https://www.gnu.org/licenses/old-licenses/gpl-2.0.html', True, False, True),
    (r'^gpl', lambda m: 'https://www.gnu.org/licenses/gpl-3.0.html', True, False, True),
    (r'^cern[ -]ohl[ -]?s', lambda m: 'https://ohwr.org/cern_ohl_s_v2.txt', True, False, True),
    (r'^cern[ -]ohl[ -]?w', lambda m: 'https://ohwr.org/cern_ohl_w_v2.txt', True, False, True),
    (r'^cern[ -]ohl[ -]?p', lambda m: 'https://ohwr.org/cern_ohl_p_v2.txt', False, False, True),
    (r'^cern[ -]ohl', lambda m: 'https://ohwr.org/project/cernohl/wikis/home', True, False, True),
    (r'^mpl', lambda m: 'https://www.mozilla.org/MPL/2.0/', True, False, True),
]


def _norm(lic):
    s = re.sub(r'\s+', ' ', str(lic or '')).strip().lower()
    s = re.sub(r'^(creative commons|cc)[ -]+attribution', 'cc by', s)
    s = s.replace('attribution-sharealike', 'by-sa').replace('attribution-noncommercial-sharealike', 'by-nc-sa')
    s = s.replace('attribution-noncommercial', 'by-nc').replace('sharealike', 'sa').replace('noncommercial', 'nc').replace('noderivatives', 'nd').replace('noderivs', 'nd')
    s = re.sub(r'^creative commons ', 'cc ', s)
    s = re.sub(r'\b(international|license|licence|version)\b', '', s)
    s = re.sub(r'\bv(?=[0-9])', '', s)
    return re.sub(r'\s+', ' ', s).strip(' .-')


def licence_info(lic, url=''):
    """The licence as the page should state it. An https url given by the spec (the author's own LICENSE file) wins over the canonical one."""
    full = re.sub(r'[\x00-\x1f<>]', ' ', str(lic or '')).strip()[:200]
    name = full[:60]
    own = str(url or '').strip()
    own = own if re.match(r'^https://[A-Za-z0-9.-]+\.[A-Za-z]{2,}(/[^\s<>"\']*)?$', own) and len(own) <= 300 else ''
    if not name:
        return {'name': '', 'url': '', 'share_alike': False, 'non_commercial': False, 'open': False}
    n = _norm(full)
    for pat, mk, sa, nc, op in TABLE:
        m = re.match(pat, n)
        if m:
            if not op:
                return {'name': name, 'url': own, 'share_alike': False, 'non_commercial': bool(nc), 'open': False}
            return {'name': name, 'url': own or mk(m), 'share_alike': sa, 'non_commercial': nc, 'open': True}
    return {'name': name, 'url': own, 'share_alike': False, 'non_commercial': False, 'open': False}


def credit_notes(info, author):
    """The sentences a page adds after the credit: the share-alike and non-commercial terms, in plain words."""
    who = author or 'the author'
    out = []
    if info.get('share_alike'):
        out.append('%s is a share-alike licence: if you share this build, or parts you changed, share them under the same licence and credit %s.' % (info['name'], who))
    if info.get('non_commercial'):
        out.append('The licence does not allow commercial use: do not sell this build or its parts.')
    return out
