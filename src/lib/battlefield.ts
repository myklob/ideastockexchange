/**
 * Battlefield of Ideas — RPG stat derivation.
 *
 * Maps platform engagement and epistemic data onto game-engine attributes
 * so a renderer can treat beliefs as battlefield units and users as
 * characters. All functions in this module are pure: they take already-
 * fetched data and return numbers. Database access lives in the API
 * routes that call into here.
 *
 * Stat scales are 0-100 unless noted; level uses a logarithmic curve.
 */

export interface BeliefUnitInput {
  /** -100..+100; net score across the argument ledger */
  positivity: number;
  /** 0..1; how settled the score is under scrutiny */
  stabilityScore: number;
  /**
   * 0..1; how strong a claim is being made (Weak..Extreme). The Arena's tank
   * reads it; no Battlefield stat does, so a bolder wording wins no round.
   */
  claimStrength: number;
  /**
   * 0..1; the belief's Verification score, the evidence half of its truth
   * score as the belief page shows it: the share of weighed evidence on the
   * supporting side. 0.5 when no evidence is filed.
   */
  verificationScore: number;
  /** Total arguments attached to this belief (both sides) */
  argumentCount: number;
  /** Arguments asserting the belief (side === "agree") */
  agreeArgumentCount: number;
  /** Arguments opposing the belief (side === "disagree") */
  disagreeArgumentCount: number;
  /** Evidence rows linked to this belief (both sides) */
  evidenceCount: number;
  /** Legal entries with side === "supporting" */
  supportingLawsCount: number;
  /** BeliefMappings where this belief is the upstream parent */
  downstreamCount: number;
  /** BeliefMappings flowing INTO this belief with side === "support" */
  upstreamSupportCount: number;
  /** Media resources linked to this belief */
  mediaCount: number;
  /** Objective criteria attached to this belief */
  criteriaCount: number;
  /** Distinct users who have voted on this belief's argument edges */
  contributorCount: number;
  /** Distinct users who voted or revised a vote on its edges in the last 24 hours */
  dailyContributorCount: number;
  /**
   * Distinct users who revised a vote on its edges: people who changed their
   * level of support. Reported with the unit; no stat reads it.
   */
  supportChangerCount: number;
}

export interface BeliefUnitStats {
  hp: number;
  /** The belief's net score (positivity) on a 0-100 scale */
  strength: number;
  attack: number;
  defense: number;
  speed: number;
  aoe: number;
  /** Overall power, the mean of POWER_STATS. The higher one wins a round. */
  overall: number;
  level: number;
  /** A short label for the unit class based on dominant stat. */
  unitClass: BeliefUnitClass;
  breakdown: {
    contentVolume: number;
    withstoodAttacks: boolean;
    defenseMultiplier: number;
  };
}

export type BeliefUnitClass =
  | 'Fortress'  // high defense
  | 'Striker'   // high attack
  | 'Scout'     // high speed
  | 'Beacon'    // high aoe
  | 'Bulwark'   // high hp
  | 'Recruit';  // nothing notable yet

export interface PlayerCharacterInput {
  /** LinkageVote rows authored by the user */
  linkageVoteCount: number;
  /** Average LinkageVote.score across this user's votes (0..1) */
  avgLinkageScore: number;
  /** Distinct argumentIds the user has voted on */
  distinctArgumentsVoted: number;
  /** Votes with direction === "positive" (or score >= 0.5) */
  agreeVotes: number;
  /** Votes with direction === "negative" (or score < 0.5) */
  disagreeVotes: number;
  /** Number of votes whose updatedAt > createdAt — i.e. user changed their mind */
  changedVoteCount: number;
  /** Trade rows authored by the user */
  tradeCount: number;
  /** User.realizedPnl (any sign) */
  realizedPnl: number;
  /** User.roi as a decimal (0.15 = +15%) */
  roi: number;
}

export interface PlayerCharacterStats {
  prowess: number;
  research: number;
  persuasion: number;
  wisdom: number;
  experience: number;
  level: number;
  overall: number;
  characterClass: PlayerCharacterClass;
}

export type PlayerCharacterClass =
  | 'Logician'   // prowess dominant
  | 'Scholar'    // research dominant
  | 'Diplomat'   // persuasion dominant
  | 'Sage'       // wisdom dominant
  | 'Initiate';  // not enough activity yet

/**
 * The stats averaged into overall power, which decides a round. Speed is left
 * out: it counts the people voting on a belief's reasons, and attention is not
 * a reason a belief should win. It is still shown, and still names the Scout.
 * No stat listed here may read a vote, or a crowd can outweigh the evidence.
 */
export const POWER_STATS = ['hp', 'strength', 'attack', 'defense', 'aoe'] as const;

/**
 * Compute battlefield-unit stats for a single belief.
 *
 * Mapping rationale:
 *   HP       ← stabilityScore (how much damage the belief can absorb).
 *   Strength ← the belief's overall score (positivity, -100..+100 → 0..100).
 *   Attack   ← the Verification score, plus the log of the argument count and
 *              the evidence count (a belief whose facts check out hits hard).
 *              Claim strength is not read: how boldly a belief is worded says
 *              nothing about whether it is right.
 *   Defense  ← supporting structure (laws, agreeing arguments, upstream
 *              support). A multiplier applies if the belief stays positive
 *              despite many opposing arguments ("withstood attacks"): it is
 *              tested by reasons filed against it, not by votes re-cast.
 *   Speed    ← contributors, all-time and in the last 24 hours, with content
 *              volume as the floor. Page views are not counted: with no user
 *              accounts a view counter is free to inflate. Not part of overall
 *              power (POWER_STATS).
 *   AoE      ← downstream dependency count (how many beliefs lean on this).
 *
 * These are game stats. Nothing in the scoring engine reads them.
 */
export function computeBeliefUnitStats(input: BeliefUnitInput): BeliefUnitStats {
  const stability = clamp01(input.stabilityScore);
  const verification = clamp01(input.verificationScore);

  const hp = round(stability * 100);
  const strength = round(clamp((input.positivity + 100) / 2, 0, 100));

  const argLog = Math.log2(input.argumentCount + 1);
  const attackRaw = 10 + verification * 50 + argLog * 8 + input.evidenceCount * 0.5;
  const attack = round(clamp(attackRaw, 0, 100));

  const withstoodAttacks =
    input.disagreeArgumentCount >= 3 && input.positivity > 0;
  const defenseMultiplier = withstoodAttacks ? 1.2 : 1.0;
  const defenseRaw =
    (10 +
      input.supportingLawsCount * 6 +
      input.agreeArgumentCount * 2 +
      input.upstreamSupportCount * 3) *
    defenseMultiplier;
  const defense = round(clamp(defenseRaw, 0, 100));

  const contentVolume =
    input.argumentCount + input.evidenceCount + input.mediaCount + input.criteriaCount;
  const speedRaw =
    10 +
    Math.log2(contentVolume + 1) * 8 +
    Math.log2(input.contributorCount + 1) * 6 +
    Math.min(input.dailyContributorCount, 10) * 3;
  const speed = round(clamp(speedRaw, 0, 100));

  const aoe = round(clamp(input.downstreamCount * 12, 0, 100));

  const scored = { hp, strength, attack, defense, aoe };
  const overall = round(
    POWER_STATS.reduce((sum, key) => sum + scored[key], 0) / POWER_STATS.length,
  );
  const level = Math.max(1, Math.floor(1 + Math.sqrt(contentVolume / 5)));

  return {
    hp,
    strength,
    attack,
    defense,
    speed,
    aoe,
    overall,
    level,
    unitClass: classifyUnit({ hp, attack, defense, speed, aoe, contentVolume }),
    breakdown: {
      contentVolume,
      withstoodAttacks,
      defenseMultiplier,
    },
  };
}

function classifyUnit(s: {
  hp: number;
  attack: number;
  defense: number;
  speed: number;
  aoe: number;
  contentVolume: number;
}): BeliefUnitClass {
  // No activity at all: the belief exists in the DB but has not entered
  // the battlefield. Classify as Recruit even if default scalar fields
  // would otherwise nudge it into Bulwark.
  if (s.contentVolume === 0 && s.defense <= 10 && s.aoe === 0) return 'Recruit';
  const peak = Math.max(s.hp, s.attack, s.defense, s.speed, s.aoe);
  if (peak < 25) return 'Recruit';
  if (peak === s.defense) return 'Fortress';
  if (peak === s.attack) return 'Striker';
  if (peak === s.aoe) return 'Beacon';
  if (peak === s.speed) return 'Scout';
  return 'Bulwark';
}

/**
 * Compute player-character stats from the activity actually tracked in the
 * schema today. LinkageVotes are the only authored content with a userId,
 * so all four stats are derived from voting activity plus trading PnL.
 *
 * When the schema later gains author tracking on Argument and Evidence,
 * upgrade callers to pass those counts here — the formula shape allows
 * dropping in `argumentsCreated` and `evidenceSubmitted` without breaking
 * existing values.
 */
export function computePlayerStats(input: PlayerCharacterInput): PlayerCharacterStats {
  const totalVotes = input.linkageVoteCount;
  const avgScore = clamp01(input.avgLinkageScore);

  const prowess = round(
    clamp(10 + avgScore * 50 + totalVotes * 0.4, 0, 100),
  );

  const research = round(
    clamp(10 + input.distinctArgumentsVoted * 2 + Math.log2(totalVotes + 1) * 4, 0, 100),
  );

  const positivePnl = Math.max(0, input.realizedPnl);
  const persuasion = round(
    clamp(10 + positivePnl / 100 + Math.max(0, input.roi) * 30 + input.tradeCount * 0.3, 0, 100),
  );

  const balance = totalVotes > 0
    ? 1 - Math.abs(input.agreeVotes - input.disagreeVotes) / totalVotes
    : 0;
  const wisdom = round(
    clamp(10 + balance * 50 + input.changedVoteCount * 4, 0, 100),
  );

  const experience =
    totalVotes * 50 +
    input.tradeCount * 25 +
    input.changedVoteCount * 75 +
    Math.max(0, input.realizedPnl) / 10;
  const level = Math.max(1, Math.floor(1 + Math.sqrt(experience / 1000)));

  const overall = round((prowess + research + persuasion + wisdom) / 4);

  return {
    prowess,
    research,
    persuasion,
    wisdom,
    experience: round(experience),
    level,
    overall,
    characterClass: classifyCharacter({ prowess, research, persuasion, wisdom }),
  };
}

function classifyCharacter(s: {
  prowess: number;
  research: number;
  persuasion: number;
  wisdom: number;
}): PlayerCharacterClass {
  const peak = Math.max(s.prowess, s.research, s.persuasion, s.wisdom);
  if (peak < 20) return 'Initiate';
  if (peak === s.prowess) return 'Logician';
  if (peak === s.research) return 'Scholar';
  if (peak === s.persuasion) return 'Diplomat';
  return 'Sage';
}

/**
 * A vote row counts as revised once it was written again more than this long
 * after it was cast. Prisma sets createdAt and updatedAt a few milliseconds
 * apart on insert, so equality cannot be the test.
 */
export const VOTE_REVISION_THRESHOLD_MS = 1000;
export const DAY_MS = 24 * 60 * 60 * 1000;

export interface VoteTimestamps {
  createdAt: Date;
  updatedAt: Date;
}

export function isRevisedVote(v: VoteTimestamps): boolean {
  return v.updatedAt.getTime() - v.createdAt.getTime() > VOTE_REVISION_THRESHOLD_MS;
}

export interface EdgeVoteRow extends VoteTimestamps {
  /** The belief whose argument edge the vote is on (Argument.parentBeliefId) */
  beliefId: number;
  userId: string;
}

export type BeliefVoteSummary = Pick<
  BeliefUnitInput,
  'contributorCount' | 'dailyContributorCount' | 'supportChangerCount'
>;

export const EMPTY_BELIEF_VOTE_SUMMARY: BeliefVoteSummary = {
  contributorCount: 0,
  dailyContributorCount: 0,
  supportChangerCount: 0,
};

/**
 * Roll linkage votes up to per-belief contributor counts. Each count is of
 * distinct users, so one person voting on ten reasons counts once.
 */
export function summarizeEdgeVotes(
  rows: EdgeVoteRow[],
  now: Date,
): Map<number, BeliefVoteSummary> {
  const since = now.getTime() - DAY_MS;
  const sets = new Map<number, { all: Set<string>; daily: Set<string>; changed: Set<string> }>();

  for (const r of rows) {
    let s = sets.get(r.beliefId);
    if (!s) {
      s = { all: new Set(), daily: new Set(), changed: new Set() };
      sets.set(r.beliefId, s);
    }
    s.all.add(r.userId);
    const lastTouched = Math.max(r.createdAt.getTime(), r.updatedAt.getTime());
    if (lastTouched >= since) s.daily.add(r.userId);
    if (isRevisedVote(r)) s.changed.add(r.userId);
  }

  const out = new Map<number, BeliefVoteSummary>();
  for (const [beliefId, s] of sets) {
    out.set(beliefId, {
      contributorCount: s.all.size,
      dailyContributorCount: s.daily.size,
      supportChangerCount: s.changed.size,
    });
  }
  return out;
}

export interface PlayerVoteRow extends VoteTimestamps {
  argumentId: number;
  score: number;
  direction: string | null;
}

export type PlayerVoteSummary = Pick<
  PlayerCharacterInput,
  | 'linkageVoteCount'
  | 'avgLinkageScore'
  | 'distinctArgumentsVoted'
  | 'agreeVotes'
  | 'disagreeVotes'
  | 'changedVoteCount'
>;

/**
 * Summarize one user's linkage votes. A vote with no recorded direction is
 * read from its score: 0.5 and above leans agree.
 */
export function summarizePlayerVotes(votes: PlayerVoteRow[]): PlayerVoteSummary {
  const total = votes.length;
  let scoreSum = 0;
  let agree = 0;
  let disagree = 0;
  let changed = 0;
  const args = new Set<number>();

  for (const v of votes) {
    scoreSum += v.score;
    args.add(v.argumentId);
    if (v.direction === 'positive' || (v.direction == null && v.score >= 0.5)) agree++;
    else if (v.direction === 'negative' || (v.direction == null && v.score < 0.5)) disagree++;
    if (isRevisedVote(v)) changed++;
  }

  return {
    linkageVoteCount: total,
    avgLinkageScore: total > 0 ? scoreSum / total : 0,
    distinctArgumentsVoted: args.size,
    agreeVotes: agree,
    disagreeVotes: disagree,
    changedVoteCount: changed,
  };
}

function clamp(value: number, min: number, max: number): number {
  return Math.max(min, Math.min(max, value));
}

function clamp01(value: number): number {
  return clamp(value, 0, 1);
}

function round(value: number): number {
  return Math.round(value * 10) / 10;
}
