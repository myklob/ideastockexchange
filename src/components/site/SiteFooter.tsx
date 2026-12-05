import Link from 'next/link'

const START = [
  { href: '/problems', label: 'The Problem' },
  { href: '/solutions', label: 'Solutions' },
  { href: '/how-it-works', label: 'How it works' },
  { href: '/demo', label: 'Live demo: chat to belief page' },
  { href: '/contribute', label: 'Contribute' },
  { href: '/faq', label: 'FAQ & Criticisms' },
  { href: '/contact', label: 'Contact' },
]

const RESOURCES = [
  { href: '/leverage', label: 'What to argue next' },
  { href: '/search', label: 'Search' },
  { href: '/protocol', label: 'Schlicht Protocol' },
  { href: '/product-reviews', label: 'Product Reviews' },
  { href: '/cba', label: 'Cost-Benefit Analysis' },
  { href: '/markets', label: 'Prediction Markets' },
  { href: '/prediction-markets-comparison', label: 'Idea Stock Exchange vs Polymarket' },
  { href: 'https://github.com/myklob/ideastockexchange/wiki', label: 'Framework wiki' },
]

const FRAMEWORK = [
  { href: '/algorithms/truth-scores', label: 'Truth' },
  { href: '/algorithms/linkage-scores', label: 'Linkage' },
  { href: '/algorithms/importance-score', label: 'Importance' },
  { href: '/algorithms/evidence-scores', label: 'Evidence' },
  { href: '/algorithms/assumptions', label: 'Assumptions' },
  { href: '/algorithms/strong-to-weak', label: 'Strong-to-Weak Spectrum' },
  { href: '/algorithms', label: 'All algorithms' },
]

const LINK = 'text-[13px] text-[var(--muted-foreground)] no-underline hover:text-[var(--foreground)] transition-colors'

function FooterLinks({ heading, links }: { heading: string; links: { href: string; label: string }[] }) {
  return (
    <div>
      <h4 className="m-0 text-sm font-bold text-[var(--foreground)]">{heading}</h4>
      <ul className="list-none p-0 mt-3 flex flex-col gap-2">
        {links.map((l) => (
          <li key={l.href}>
            {l.href.startsWith('http') ? (
              <a href={l.href} target="_blank" rel="noopener noreferrer" className={LINK}>{l.label}</a>
            ) : (
              <Link href={l.href} className={LINK}>{l.label}</Link>
            )}
          </li>
        ))}
      </ul>
    </div>
  )
}

export function SiteFooter() {
  return (
    <footer className="border-t border-[var(--border)] mt-16 bg-[var(--background)]">
      <div className="max-w-[var(--container-max)] mx-auto px-4 sm:px-6 py-10 grid gap-8 sm:grid-cols-2 lg:grid-cols-4">
        <div>
          <h4 className="m-0 text-sm font-bold text-[var(--foreground)]">Idea Stock Exchange</h4>
          <p className="text-[13px] text-[var(--muted-foreground)] mt-2 leading-relaxed">
            Computational Epistemology Platform. Making confidence inspectable.
          </p>
        </div>
        <FooterLinks heading="Start here" links={START} />
        <FooterLinks heading="Resources" links={RESOURCES} />
        <FooterLinks heading="Framework" links={FRAMEWORK} />
      </div>
      <div className="border-t border-[var(--border)] px-6 py-5 text-center text-[13px] text-[var(--muted-foreground)]">
        No ideological ownership. Good ideas win by surviving reality.
      </div>
    </footer>
  )
}
