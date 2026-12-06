'use client'
import { useEffect } from 'react'
import { usePathname } from 'next/navigation'

// Copies each wide table's column headings onto its cells as data-label and marks the table
// data-stack, so the phone CSS in globals.css can show every row as a labelled card instead of a
// sideways-scrolling grid of 80px columns. Attributes, not classes: React re-renders would reset
// a className but leave attributes it never set alone.
function expand(row: HTMLTableRowElement): string[] {
  const out: string[] = []
  for (const cell of row.cells) for (let i = 0; i < cell.colSpan; i++) out.push(cell.textContent?.trim() ?? '')
  return out
}

function label() {
  for (const t of document.querySelectorAll<HTMLTableElement>('table')) {
    if (t.dataset.stack === 'off' || t.querySelector('td[data-label]:not([data-auto])')) continue
    const rows = t.tHead?.rows
    const head = rows?.[rows.length - 1]
    if (!head) continue
    const headers = expand(head)
    if (headers.length < 3) continue
    // A group row above the headings naming two or more sides (Supporting | Weakening) means each
    // row holds one entry per side, so each side's cells are introduced by the side's name and a
    // side with nothing in this row is dropped rather than shown as a card of blank labels.
    const groups = rows.length > 1 ? expand(rows[rows.length - 2]) : []
    const paired = new Set(groups.filter(Boolean)).size > 1 && groups.length === headers.length
    t.setAttribute('data-stack', paired ? 'paired' : '')
    for (const body of t.tBodies) {
      for (const tr of body.rows) {
        let col = 0
        let prev: string | null = null
        const bySide = new Map<string, HTMLTableCellElement[]>()
        for (const cell of tr.cells) {
          if (cell.colSpan === 1 && !cell.hasAttribute('data-label')) {
            cell.setAttribute('data-label', headers[col] ?? '')
            cell.setAttribute('data-auto', '')
          }
          if (paired && cell.colSpan === 1) {
            const side = groups[col]
            if (side !== prev) cell.setAttribute('data-group', side)
            prev = side
            bySide.set(side, [...(bySide.get(side) ?? []), cell])
          }
          col += cell.colSpan
        }
        for (const cells of bySide.values()) {
          const empty = cells.every(c => !c.textContent?.replace(/ /g, '').trim())
          for (const c of cells) c.toggleAttribute('data-empty', empty)
        }
      }
    }
  }
}

export function PhoneTables() {
  const path = usePathname()
  useEffect(() => {
    let frame = 0
    const schedule = () => {
      cancelAnimationFrame(frame)
      frame = requestAnimationFrame(label)
    }
    schedule()
    const observer = new MutationObserver(schedule)
    observer.observe(document.body, { childList: true, subtree: true })
    return () => {
      observer.disconnect()
      cancelAnimationFrame(frame)
    }
  }, [path])
  return null
}
