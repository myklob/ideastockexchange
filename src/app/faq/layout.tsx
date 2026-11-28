import type { Metadata } from 'next';

export const metadata: Metadata = {
  title: 'FAQ and Criticisms — Idea Stock Exchange',
  description:
    'Eighteen common questions and objections, organized by topic: whether this is worth your time, whether the scoring can resist manipulation, who runs it, and how it differs from Wikipedia and Kialo.',
};

export default function FAQLayout({ children }: { children: React.ReactNode }) {
  return children;
}
