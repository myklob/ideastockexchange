/**
 * Unit tests for the Battlefield-of-Ideas stat derivation library.
 *
 * The library is pure: tests pass plain inputs and check the resulting
 * stat block. No DB.
 */

import { describe, it, expect } from 'vitest'
import {
  computeBeliefUnitStats,
  computePlayerStats,
  summarizeEdgeVotes,
  summarizePlayerVotes,
  DAY_MS,
  POWER_STATS,
  type BeliefUnitInput,
  type PlayerCharacterInput,
} from '../../../src/lib/battlefield'

const baseUnit = (): BeliefUnitInput => ({
  positivity: 0,
  stabilityScore: 0.5,
  claimStrength: 0.5,
  verificationScore: 0.5,
  argumentCount: 0,
  agreeArgumentCount: 0,
  disagreeArgumentCount: 0,
  evidenceCount: 0,
  supportingLawsCount: 0,
  downstreamCount: 0,
  upstreamSupportCount: 0,
  mediaCount: 0,
  criteriaCount: 0,
  contributorCount: 0,
  dailyContributorCount: 0,
  supportChangerCount: 0,
})

const basePlayer = (): PlayerCharacterInput => ({
  linkageVoteCount: 0,
  avgLinkageScore: 0,
  distinctArgumentsVoted: 0,
  agreeVotes: 0,
  disagreeVotes: 0,
  changedVoteCount: 0,
  tradeCount: 0,
  realizedPnl: 0,
  roi: 0,
})

describe('computeBeliefUnitStats', () => {
  it('produces a valid stat block for a brand-new belief', () => {
    const stats = computeBeliefUnitStats(baseUnit())
    expect(stats.hp).toBe(50)
    expect(stats.attack).toBeGreaterThan(0)
    expect(stats.defense).toBeGreaterThan(0)
    expect(stats.level).toBe(1)
    expect(stats.unitClass).toBe('Recruit')
  })

  it('clamps every stat to the 0-100 range', () => {
    const huge: BeliefUnitInput = {
      ...baseUnit(),
      stabilityScore: 1,
      claimStrength: 1,
      verificationScore: 1,
      argumentCount: 500,
      agreeArgumentCount: 400,
      disagreeArgumentCount: 100,
      evidenceCount: 1000,
      supportingLawsCount: 50,
      downstreamCount: 100,
      upstreamSupportCount: 50,
      mediaCount: 100,
      criteriaCount: 100,
      positivity: 100,
      contributorCount: 10_000,
      dailyContributorCount: 5_000,
      supportChangerCount: 5_000,
    }
    const stats = computeBeliefUnitStats(huge)
    for (const key of ['hp', 'strength', 'attack', 'defense', 'speed', 'aoe', 'overall'] as const) {
      expect(stats[key]).toBeGreaterThanOrEqual(0)
      expect(stats[key]).toBeLessThanOrEqual(100)
    }
  })

  it('HP tracks stabilityScore directly', () => {
    expect(computeBeliefUnitStats({ ...baseUnit(), stabilityScore: 0.0 }).hp).toBe(0)
    expect(computeBeliefUnitStats({ ...baseUnit(), stabilityScore: 0.25 }).hp).toBe(25)
    expect(computeBeliefUnitStats({ ...baseUnit(), stabilityScore: 1.0 }).hp).toBe(100)
  })

  it('AoE scales with downstream dependency count', () => {
    const a = computeBeliefUnitStats({ ...baseUnit(), downstreamCount: 0 })
    const b = computeBeliefUnitStats({ ...baseUnit(), downstreamCount: 5 })
    const c = computeBeliefUnitStats({ ...baseUnit(), downstreamCount: 20 })
    expect(a.aoe).toBe(0)
    expect(b.aoe).toBeGreaterThan(a.aoe)
    expect(c.aoe).toBeGreaterThan(b.aoe)
  })

  it('a belief that survived many opposing arguments gets a defense multiplier', () => {
    const without = computeBeliefUnitStats({
      ...baseUnit(),
      agreeArgumentCount: 5,
      disagreeArgumentCount: 0,
      positivity: 50,
    })
    const survived = computeBeliefUnitStats({
      ...baseUnit(),
      agreeArgumentCount: 5,
      disagreeArgumentCount: 8,
      positivity: 50,
    })
    expect(survived.breakdown.withstoodAttacks).toBe(true)
    expect(without.breakdown.withstoodAttacks).toBe(false)
    expect(survived.breakdown.defenseMultiplier).toBeGreaterThan(without.breakdown.defenseMultiplier)
  })

  it('a heavily fortified belief is classified Fortress', () => {
    const stats = computeBeliefUnitStats({
      ...baseUnit(),
      supportingLawsCount: 10,
      agreeArgumentCount: 20,
      upstreamSupportCount: 10,
    })
    expect(stats.unitClass).toBe('Fortress')
  })

  it('a belief with many downstream dependencies is classified Beacon', () => {
    const stats = computeBeliefUnitStats({ ...baseUnit(), downstreamCount: 9 })
    expect(stats.unitClass).toBe('Beacon')
  })

  it('strength maps the belief score from -100..+100 onto 0..100', () => {
    expect(computeBeliefUnitStats({ ...baseUnit(), positivity: -100 }).strength).toBe(0)
    expect(computeBeliefUnitStats({ ...baseUnit(), positivity: 0 }).strength).toBe(50)
    expect(computeBeliefUnitStats({ ...baseUnit(), positivity: 60 }).strength).toBe(80)
    expect(computeBeliefUnitStats({ ...baseUnit(), positivity: 100 }).strength).toBe(100)
  })

  it('a higher-scoring belief has more overall power, all else equal', () => {
    const weak = computeBeliefUnitStats({ ...baseUnit(), positivity: -50 })
    const strong = computeBeliefUnitStats({ ...baseUnit(), positivity: 50 })
    expect(strong.overall).toBeGreaterThan(weak.overall)
  })

  it('attack follows the verification score', () => {
    const refuted = computeBeliefUnitStats({ ...baseUnit(), verificationScore: 0 })
    const untested = computeBeliefUnitStats(baseUnit())
    const verified = computeBeliefUnitStats({ ...baseUnit(), verificationScore: 1 })
    expect(refuted.attack).toBe(10)
    expect(untested.attack).toBe(35)
    expect(verified.attack).toBe(60)
    expect(verified.overall).toBeGreaterThan(untested.overall)
    expect(untested.overall).toBeGreaterThan(refuted.overall)
  })

  it('how boldly a belief is worded moves no stat', () => {
    const modest = computeBeliefUnitStats({ ...baseUnit(), argumentCount: 6, evidenceCount: 3, claimStrength: 0 })
    const extreme = computeBeliefUnitStats({ ...baseUnit(), argumentCount: 6, evidenceCount: 3, claimStrength: 1 })
    expect(extreme).toEqual(modest)
  })

  it('overall power is the mean of five stats, and speed is not one of them', () => {
    expect([...POWER_STATS]).toEqual(['hp', 'strength', 'attack', 'defense', 'aoe'])
    const stats = computeBeliefUnitStats({
      ...baseUnit(),
      positivity: 40,
      stabilityScore: 0.8,
      verificationScore: 0.9,
      argumentCount: 7,
      agreeArgumentCount: 5,
      evidenceCount: 4,
      downstreamCount: 3,
      contributorCount: 12,
      dailyContributorCount: 4,
    })
    const mean = (stats.hp + stats.strength + stats.attack + stats.defense + stats.aoe) / 5
    expect(stats.overall).toBeCloseTo(mean, 1)
    expect(stats.speed).toBeGreaterThan(0)
  })

  it('the people voting on a belief raise its speed and leave its overall power alone', () => {
    const quiet = computeBeliefUnitStats({ ...baseUnit(), argumentCount: 4 })
    const crowded = computeBeliefUnitStats({
      ...baseUnit(),
      argumentCount: 4,
      contributorCount: 10_000,
      dailyContributorCount: 5_000,
    })
    expect(crowded.speed).toBeGreaterThan(quiet.speed)
    expect(crowded.overall).toBe(quiet.overall)
  })

  it('a bolder, more popular belief loses the round to a better-evidenced one, all else equal', () => {
    const shared = { ...baseUnit(), positivity: 20, argumentCount: 8, agreeArgumentCount: 4, evidenceCount: 5 }
    const loud = computeBeliefUnitStats({
      ...shared,
      claimStrength: 1,
      contributorCount: 10_000,
      dailyContributorCount: 5_000,
      verificationScore: 0.3,
    })
    const evidenced = computeBeliefUnitStats({
      ...shared,
      claimStrength: 0.2,
      contributorCount: 0,
      dailyContributorCount: 0,
      verificationScore: 0.9,
    })
    expect(loud.speed).toBeGreaterThan(evidenced.speed)
    expect(evidenced.overall).toBeGreaterThan(loud.overall)
  })

  it('speed rises with contributors, and faster with contributors active today', () => {
    const none = computeBeliefUnitStats({ ...baseUnit(), argumentCount: 4 })
    const allTime = computeBeliefUnitStats({ ...baseUnit(), argumentCount: 4, contributorCount: 8 })
    const today = computeBeliefUnitStats({
      ...baseUnit(),
      argumentCount: 4,
      contributorCount: 8,
      dailyContributorCount: 5,
    })
    expect(allTime.speed).toBeGreaterThan(none.speed)
    expect(today.speed).toBeGreaterThan(allTime.speed)
  })

  it('defense rises with the number of people who changed their level of support', () => {
    const base = { ...baseUnit(), argumentCount: 3, agreeArgumentCount: 3 }
    const steady = computeBeliefUnitStats(base)
    const reconsidered = computeBeliefUnitStats({ ...base, supportChangerCount: 4 })
    expect(reconsidered.defense).toBeGreaterThan(steady.defense)
  })

  it('a belief whose only activity is people changing their support has left Recruit', () => {
    const stats = computeBeliefUnitStats({ ...baseUnit(), supportChangerCount: 4 })
    expect(stats.unitClass).not.toBe('Recruit')
  })
})

describe('summarizeEdgeVotes', () => {
  const now = new Date('2026-11-28T12:00:00Z')
  const at = (msAgo: number) => new Date(now.getTime() - msAgo)

  it('counts distinct users per belief, not votes', () => {
    const summary = summarizeEdgeVotes(
      [
        { beliefId: 1, userId: 'a', createdAt: at(DAY_MS * 3), updatedAt: at(DAY_MS * 3) },
        { beliefId: 1, userId: 'a', createdAt: at(DAY_MS * 3), updatedAt: at(DAY_MS * 3) },
        { beliefId: 1, userId: 'b', createdAt: at(DAY_MS * 3), updatedAt: at(DAY_MS * 3) },
        { beliefId: 2, userId: 'a', createdAt: at(DAY_MS * 3), updatedAt: at(DAY_MS * 3) },
      ],
      now,
    )
    expect(summary.get(1)?.contributorCount).toBe(2)
    expect(summary.get(2)?.contributorCount).toBe(1)
    expect(summary.has(3)).toBe(false)
  })

  it('counts a contributor as daily when a vote was cast or revised in the last 24 hours', () => {
    const summary = summarizeEdgeVotes(
      [
        { beliefId: 1, userId: 'old', createdAt: at(DAY_MS * 5), updatedAt: at(DAY_MS * 5) },
        { beliefId: 1, userId: 'new', createdAt: at(1000 * 60), updatedAt: at(1000 * 60) },
        { beliefId: 1, userId: 'revised', createdAt: at(DAY_MS * 5), updatedAt: at(1000 * 60) },
      ],
      now,
    )
    expect(summary.get(1)?.dailyContributorCount).toBe(2)
  })

  it('counts a support changer only when a vote was written again after it was cast', () => {
    const cast = at(DAY_MS * 2)
    const summary = summarizeEdgeVotes(
      [
        { beliefId: 1, userId: 'insert-jitter', createdAt: cast, updatedAt: new Date(cast.getTime() + 5) },
        { beliefId: 1, userId: 'changed', createdAt: cast, updatedAt: at(DAY_MS) },
      ],
      now,
    )
    expect(summary.get(1)?.supportChangerCount).toBe(1)
  })
})

describe('summarizePlayerVotes', () => {
  const t = new Date('2026-11-01T00:00:00Z')
  const later = new Date('2026-11-02T00:00:00Z')

  it('returns zeros for a player with no votes', () => {
    const s = summarizePlayerVotes([])
    expect(s.linkageVoteCount).toBe(0)
    expect(s.avgLinkageScore).toBe(0)
    expect(s.changedVoteCount).toBe(0)
  })

  it('reads direction when recorded and the score when not', () => {
    const s = summarizePlayerVotes([
      { argumentId: 1, score: 0.2, direction: 'positive', createdAt: t, updatedAt: t },
      { argumentId: 2, score: 0.8, direction: null, createdAt: t, updatedAt: t },
      { argumentId: 3, score: 0.1, direction: null, createdAt: t, updatedAt: later },
      { argumentId: 3, score: 0.9, direction: 'negative', createdAt: t, updatedAt: t },
    ])
    expect(s.linkageVoteCount).toBe(4)
    expect(s.distinctArgumentsVoted).toBe(3)
    expect(s.agreeVotes).toBe(2)
    expect(s.disagreeVotes).toBe(2)
    expect(s.changedVoteCount).toBe(1)
    expect(s.avgLinkageScore).toBeCloseTo(0.5)
  })
})

describe('computePlayerStats', () => {
  it('produces a baseline stat block for a brand-new player', () => {
    const stats = computePlayerStats(basePlayer())
    expect(stats.prowess).toBe(10)
    expect(stats.research).toBe(10)
    expect(stats.persuasion).toBe(10)
    expect(stats.wisdom).toBe(10)
    expect(stats.experience).toBe(0)
    expect(stats.level).toBe(1)
    expect(stats.characterClass).toBe('Initiate')
  })

  it('clamps every stat to the 0-100 range', () => {
    const huge: PlayerCharacterInput = {
      linkageVoteCount: 1000,
      avgLinkageScore: 1,
      distinctArgumentsVoted: 1000,
      agreeVotes: 500,
      disagreeVotes: 500,
      changedVoteCount: 500,
      tradeCount: 1000,
      realizedPnl: 1_000_000,
      roi: 10,
    }
    const stats = computePlayerStats(huge)
    for (const key of ['prowess', 'research', 'persuasion', 'wisdom', 'overall'] as const) {
      expect(stats[key]).toBeGreaterThanOrEqual(0)
      expect(stats[key]).toBeLessThanOrEqual(100)
    }
  })

  it('XP is a weighted sum and level is logarithmic', () => {
    const a = computePlayerStats({ ...basePlayer(), linkageVoteCount: 20, tradeCount: 4 })
    expect(a.experience).toBe(20 * 50 + 4 * 25)
    expect(a.level).toBeGreaterThanOrEqual(1)

    const b = computePlayerStats({ ...basePlayer(), linkageVoteCount: 200, tradeCount: 40 })
    expect(b.level).toBeGreaterThan(a.level)
  })

  it('balanced agree/disagree voting raises wisdom; one-sided voting depresses it', () => {
    const balanced = computePlayerStats({
      ...basePlayer(),
      linkageVoteCount: 20,
      agreeVotes: 10,
      disagreeVotes: 10,
    })
    const oneSided = computePlayerStats({
      ...basePlayer(),
      linkageVoteCount: 20,
      agreeVotes: 20,
      disagreeVotes: 0,
    })
    expect(balanced.wisdom).toBeGreaterThan(oneSided.wisdom)
  })

  it('changing one\'s mind on votes contributes to wisdom and XP', () => {
    const stuck = computePlayerStats({ ...basePlayer(), linkageVoteCount: 10 })
    const flexible = computePlayerStats({
      ...basePlayer(),
      linkageVoteCount: 10,
      changedVoteCount: 5,
    })
    expect(flexible.wisdom).toBeGreaterThan(stuck.wisdom)
    expect(flexible.experience).toBeGreaterThan(stuck.experience)
  })

  it('a player whose dominant stat is research is classified Scholar', () => {
    const stats = computePlayerStats({
      ...basePlayer(),
      linkageVoteCount: 10,
      distinctArgumentsVoted: 30,
    })
    expect(stats.characterClass).toBe('Scholar')
  })

  it('positive realized PnL drives persuasion', () => {
    const losing = computePlayerStats({ ...basePlayer(), realizedPnl: -500 })
    const winning = computePlayerStats({ ...basePlayer(), realizedPnl: 5000, roi: 0.5 })
    expect(winning.persuasion).toBeGreaterThan(losing.persuasion)
  })
})
