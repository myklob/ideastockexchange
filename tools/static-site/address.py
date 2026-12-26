"""The web address the site is published at.

The publish workflow passes the address GitHub Pages serves the site from (`ISE_ADDRESS`), so the first publish after the
owner saves a new address there carries that address on every page. If the new address is not OWN, set OWN to it first:
intake is not told what GitHub serves, and knows a pasted address as the site's own only when it is FIRST or OWN.
Everything else, the tests included, uses FIRST. GitHub sends every address under FIRST on to the new one, so an address written before the move
still opens, and both are read as the site's own wherever one is pasted (`PAGE`)."""
import os, re

FIRST = 'https://myklob.github.io/ideastockexchange/beliefs/'
OWN = 'https://debate.ideastockexchange.org/beliefs/'


def of(served):
    """The address of the belief pages, from the address GitHub serves the site at: they are one folder down."""
    served = (served or '').strip().rstrip('/')
    if not served: return FIRST
    # GitHub gives an address of the site's own as http until its certificate is issued
    served = re.sub(r'^http://', 'https://', served)
    if not re.fullmatch(r'https://[A-Za-z0-9.-]+(?:/[A-Za-z0-9._-]+)*', served):
        raise SystemExit(f'ISE_ADDRESS is not a web address: {served!r}')
    return served + '/beliefs/'


SITE = of(os.environ.get('ISE_ADDRESS'))
SHORT = SITE.split('://', 1)[1]

HOSTS = sorted({a.split('/')[2] for a in (FIRST, OWN, SITE)})

# the site's own address as a person may paste it, with or without https:// or www.
PAGE = r'(?:https?://)?(?:www\.)?(?:' + '|'.join(sorted({re.escape(a.split('://', 1)[1]) for a in (FIRST, OWN, SITE)})) + ')'
