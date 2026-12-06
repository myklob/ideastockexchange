import type { Metadata } from 'next'

export const metadata: Metadata = {
  title: 'New Debate Topic — Idea Stock Exchange',
  description: 'Start a debate topic page, written by hand or drafted with AI.',
}

export default function NewDebateTopicLayout({ children }: { children: React.ReactNode }) {
  return children
}
