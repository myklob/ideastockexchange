interface InvitationBlockProps {
  hook?: string | null
  question?: string | null
  ask?: string | null
}

/**
 * The boxed block under the heading (template: INVITATION BLOCK): what the author typed for this page,
 * the hook, the one question the page dissects, and one slot a newcomer can fill. It is not a summary of
 * the topic, which Rule 2 forbids. A part nobody typed is left out and a page with none of them has no
 * box: the sentences once printed on every page alike said nothing about the page.
 */
export default function InvitationBlock({ hook, question, ask }: InvitationBlockProps) {
  const h = (hook ?? '').trim()
  const q = (question ?? '').trim()
  const a = (ask ?? '').trim()
  if (!h && !q && !a) return null
  return (
    <div className="border-2 border-[#0055a4] bg-[#f4f9ff] px-[18px] py-4 my-[18px]">
      {h && <p className="m-0 mb-[10px] text-[15px] font-bold">{h}</p>}
      {q && <p className="m-0 mb-[10px] text-[15px]">{q}</p>}
      {a && (
        <p className="m-0 text-[13px] px-[10px] py-2 bg-white border-l-[3px] border-[#0055a4]">{a}</p>
      )}
    </div>
  )
}
