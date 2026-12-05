// Database helpers for DebateTopic — serialize/deserialize JSON fields

import { prisma } from '@/lib/prisma';
import type {
  DebateTopic,
  DebateTopicExternal,
  DebatePosition,
  DebateClaimStrength,
  DebateEscalation,
  DebateAssumption,
  DebateAbstractionRung,
  DebateCoreValues,
  DebateCommonGround,
  DebateEvidence,
  DebateObjectiveCriteria,
  DebateMediaResource,
  DebateRelatedTopic,
} from '@/core/types/debate-topic';

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const db = prisma as any;

function parseJson<T>(raw: string | null | undefined, fallback: T): T {
  if (!raw) return fallback;
  try {
    return JSON.parse(raw) as T;
  } catch {
    return fallback;
  }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any
function mapTopicFromDb(row: any): DebateTopic {
  const external: DebateTopicExternal = {
    wikipediaUrl: row.wikipediaUrl ?? undefined,
    deweyDecimal: row.deweyDecimal ?? undefined,
    locSubjectHeading: row.locSubjectHeading ?? undefined,
    locUrl: row.locUrl ?? undefined,
    stanfordUrl: row.stanfordUrl ?? undefined,
  };

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const positions: DebatePosition[] = (row.positions ?? []).map((p: any): DebatePosition => ({
    id: p.id,
    positionScore: p.positionScore,
    positionLabel: p.positionLabel,
    coreBelief: p.coreBelief,
    topArgument: p.topArgument,
    beliefScore: p.beliefScore,
    mediaUrl: p.mediaUrl ?? undefined,
    evidenceId: p.evidenceId ?? undefined,
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const claimStrengthLevels: DebateClaimStrength[] = (row.claimStrengthLevels ?? []).map((m: any): DebateClaimStrength => ({
    id: m.id,
    sortOrder: m.sortOrder,
    strengthLevel: m.strengthLevel,
    strengthPercent: m.strengthPercent,
    sublabel: m.sublabel,
    proExample: m.proExample,
    antiExample: m.antiExample,
    scopeDescription: m.scopeDescription,
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const escalationLevels: DebateEscalation[] = (row.escalationLevels ?? []).map((e: any): DebateEscalation => ({
    id: e.id,
    level: e.level,
    levelLabel: e.levelLabel,
    description: e.description,
    example: e.example,
    principles: e.principles,
    proDescription: e.proDescription ?? '',
    antiDescription: e.antiDescription ?? '',
    proExample: e.proExample ?? '',
    antiExample: e.antiExample ?? '',
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const assumptions: DebateAssumption[] = (row.assumptions ?? []).map((a: any): DebateAssumption => ({
    id: a.id,
    positionRange: a.positionRange,
    positionLabel: a.positionLabel,
    assumptions: parseJson<string[]>(a.assumptions, []),
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const abstractionRungs: DebateAbstractionRung[] = (row.abstractionRungs ?? []).map((r: any): DebateAbstractionRung => ({
    id: r.id,
    sortOrder: r.sortOrder,
    rungLabel: r.rungLabel,
    proChain: r.proChain,
    conChain: r.conChain,
    rungType: r.rungType ?? 'rung',
    branchName: r.branchName ?? undefined,
  }));

  let coreValues: DebateCoreValues | undefined;
  if (row.coreValues) {
    const cv = row.coreValues;
    coreValues = {
      supportingAdvertised: parseJson<string[]>(cv.supportingAdvertised, []),
      supportingActual: parseJson<string[]>(cv.supportingActual, []),
      opposingAdvertised: parseJson<string[]>(cv.opposingAdvertised, []),
      opposingActual: parseJson<string[]>(cv.opposingActual, []),
    };
  }

  let commonGround: DebateCommonGround | undefined;
  if (row.commonGround) {
    const cg = row.commonGround;
    commonGround = {
      agreements: parseJson<string[]>(cg.agreements, []),
      valueConflicts: parseJson<string[]>(cg.valueConflicts, []),
      compromises: parseJson<string[]>(cg.compromises, []),
    };
  }

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const evidenceItems: DebateEvidence[] = (row.evidenceItems ?? []).map((e: any): DebateEvidence => {
    const engine = e.engineEvidence ?? null;
    return {
      id: e.id,
      side: e.side,
      title: e.title,
      source: e.source,
      finding: e.finding,
      // Bridged rows derive from the engine node (audit lock made real for
      // the ledger); unlinked rows keep their stored copies and render as
      // seed illustrations. EVS is ~0–1; quality displays as 0–100.
      qualityScore: engine
        ? Math.max(0, Math.min(100, Math.round(engine.evsScore * 100)))
        : e.qualityScore,
      qualityLabel: e.qualityLabel,
      url: e.url ?? undefined,
      tier: e.tier ?? undefined,
      argument: e.argument || undefined,
      linkage: engine ? engine.linkageScore : e.linkage ?? undefined,
      standing: engine ? engine.verificationStatus ?? 'UNVERIFIED' : e.standing ?? undefined,
      engineEvidenceId: e.engineEvidenceId ?? undefined,
      derivedFromEngine: Boolean(engine),
    };
  });

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const objectiveCriteria: DebateObjectiveCriteria[] = (row.objectiveCriteria ?? []).map((c: any): DebateObjectiveCriteria => ({
    id: c.id,
    name: c.name,
    description: c.description,
    criteriaScore: c.criteriaScore,
    validity: c.validity,
    reliability: c.reliability,
    linkage: c.linkage,
    importance: c.importance,
    url: c.url ?? undefined,
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const mediaResources: DebateMediaResource[] = (row.mediaResources ?? []).map((m: any): DebateMediaResource => ({
    id: m.id,
    title: m.title,
    medium: m.medium,
    biasOrTone: m.biasOrTone,
    positivity: m.positivity,
    magnitude: m.magnitude,
    escalation: m.escalation,
    keyInsight: m.keyInsight,
    url: m.url ?? undefined,
  }));

  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  const relatedTopics: DebateRelatedTopic[] = (row.relatedTopics ?? []).map((r: any): DebateRelatedTopic => ({
    id: r.id,
    relationType: r.relationType,
    relatedTitle: r.relatedTitle,
    relatedSlug: r.relatedSlug ?? undefined,
    relatedUrl: r.relatedUrl ?? undefined,
  }));

  return {
    id: row.id,
    slug: row.slug,
    title: row.title,
    categoryPath: parseJson<string[]>(row.categoryPath, []),
    external,
    definition: row.definition,
    scope: row.scope,
    assumptionKeyInsight: row.assumptionKeyInsight ?? undefined,
    importanceScore: row.importanceScore ?? 0,
    evidenceDepth: row.evidenceDepth ?? 'Med',
    controversyRating: row.controversyRating ?? 0,
    positions: positions.sort((a, b) => a.positionScore - b.positionScore),
    claimStrengthLevels: claimStrengthLevels.sort((a, b) => a.sortOrder - b.sortOrder),
    escalationLevels: escalationLevels.sort((a, b) => a.level - b.level),
    assumptions,
    abstractionRungs: abstractionRungs.sort((a, b) => a.sortOrder - b.sortOrder),
    coreValues,
    commonGround,
    evidenceItems,
    objectiveCriteria: objectiveCriteria.sort((a, b) => b.criteriaScore - a.criteriaScore),
    mediaResources,
    relatedTopics,
    createdAt: row.createdAt,
    updatedAt: row.updatedAt,
  };
}

const FULL_INCLUDE = {
  positions: true,
  claimStrengthLevels: true,
  escalationLevels: true,
  assumptions: true,
  abstractionRungs: true,
  coreValues: true,
  commonGround: true,
  // id order keeps evidenceIndex → row mapping stable after nested creates.
  // engineEvidence is the bridge: linked rows derive quality/linkage/standing
  // from the engine node instead of trusting stored copies.
  evidenceItems: {
    orderBy: { id: 'asc' },
    include: {
      engineEvidence: {
        select: { id: true, evsScore: true, linkageScore: true, verificationStatus: true },
      },
    },
  },
  objectiveCriteria: true,
  mediaResources: true,
  relatedTopics: true,
} as const;

export async function getDebateTopic(slug: string): Promise<DebateTopic | null> {
  const row = await db.debateTopic.findUnique({
    where: { slug },
    include: FULL_INCLUDE,
  });
  if (!row) return null;
  const topic = mapTopicFromDb(row);

  // A related topic can name a slug before its page exists; link it only once it does.
  const wanted = topic.relatedTopics.flatMap((t) => (t.relatedSlug ? [t.relatedSlug] : []));
  if (wanted.length > 0) {
    const found: Array<{ slug: string }> = await db.debateTopic.findMany({
      where: { slug: { in: wanted } },
      select: { slug: true },
    });
    const existing = new Set(found.map((f) => f.slug));
    topic.relatedTopics = topic.relatedTopics.map((t) =>
      t.relatedSlug && !existing.has(t.relatedSlug) ? { ...t, relatedSlug: undefined } : t,
    );
  }
  return topic;
}

export async function listDebateTopics(): Promise<
  Array<{ id: number; slug: string; title: string; categoryPath: string[]; createdAt: Date }>
> {
  const rows = await db.debateTopic.findMany({
    select: { id: true, slug: true, title: true, categoryPath: true, createdAt: true },
    orderBy: { title: 'asc' },
  });
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
  return rows.map((r: any) => ({
    id: r.id,
    slug: r.slug,
    title: r.title,
    categoryPath: parseJson<string[]>(r.categoryPath, []),
    createdAt: r.createdAt,
  }));
}

export async function createDebateTopic(data: DebateTopic): Promise<DebateTopic> {
  const created = await db.debateTopic.create({
    data: {
      slug: data.slug,
      title: data.title,
      categoryPath: JSON.stringify(data.categoryPath),
      wikipediaUrl: data.external.wikipediaUrl ?? null,
      deweyDecimal: data.external.deweyDecimal ?? null,
      locSubjectHeading: data.external.locSubjectHeading ?? null,
      locUrl: data.external.locUrl ?? null,
      stanfordUrl: data.external.stanfordUrl ?? null,
      definition: data.definition,
      scope: data.scope,
      assumptionKeyInsight: data.assumptionKeyInsight ?? null,
      importanceScore: data.importanceScore ?? 0,
      evidenceDepth: data.evidenceDepth ?? 'Med',
      controversyRating: data.controversyRating ?? 0,
      positions: {
        create: data.positions.map((p) => ({
          positionScore: p.positionScore,
          positionLabel: p.positionLabel,
          coreBelief: p.coreBelief,
          topArgument: p.topArgument,
          beliefScore: p.beliefScore,
          mediaUrl: p.mediaUrl ?? null,
        })),
      },
      claimStrengthLevels: {
        create: (data.claimStrengthLevels ?? []).map((m) => ({
          sortOrder: m.sortOrder,
          strengthLevel: m.strengthLevel,
          strengthPercent: m.strengthPercent,
          sublabel: m.sublabel,
          proExample: m.proExample,
          antiExample: m.antiExample,
          scopeDescription: m.scopeDescription,
        })),
      },
      escalationLevels: {
        create: data.escalationLevels.map((e) => ({
          level: e.level,
          levelLabel: e.levelLabel,
          description: e.description,
          example: e.example,
          principles: e.principles,
          proDescription: e.proDescription ?? '',
          antiDescription: e.antiDescription ?? '',
          proExample: e.proExample ?? '',
          antiExample: e.antiExample ?? '',
        })),
      },
      assumptions: {
        create: data.assumptions.map((a) => ({
          positionRange: a.positionRange,
          positionLabel: a.positionLabel,
          assumptions: JSON.stringify(a.assumptions),
        })),
      },
      abstractionRungs: {
        create: data.abstractionRungs.map((r) => ({
          sortOrder: r.sortOrder,
          rungLabel: r.rungLabel,
          proChain: r.proChain,
          conChain: r.conChain,
          rungType: r.rungType ?? 'rung',
          branchName: r.branchName ?? null,
        })),
      },
      ...(data.coreValues
        ? {
            coreValues: {
              create: {
                supportingAdvertised: JSON.stringify(data.coreValues.supportingAdvertised),
                supportingActual: JSON.stringify(data.coreValues.supportingActual),
                opposingAdvertised: JSON.stringify(data.coreValues.opposingAdvertised),
                opposingActual: JSON.stringify(data.coreValues.opposingActual),
              },
            },
          }
        : {}),
      ...(data.commonGround
        ? {
            commonGround: {
              create: {
                agreements: JSON.stringify(data.commonGround.agreements),
                valueConflicts: JSON.stringify(data.commonGround.valueConflicts ?? []),
                compromises: JSON.stringify(data.commonGround.compromises),
              },
            },
          }
        : {}),
      evidenceItems: {
        create: data.evidenceItems.map((e) => ({
          side: e.side,
          title: e.title,
          source: e.source,
          finding: e.finding,
          qualityScore: e.qualityScore,
          qualityLabel: e.qualityLabel,
          url: e.url ?? null,
          tier: e.tier ?? 'T2',
          argument: e.argument ?? '',
          linkage: e.linkage ?? null,
          standing: e.standing ?? 'UNVERIFIED',
        })),
      },
      objectiveCriteria: {
        create: data.objectiveCriteria.map((c) => ({
          name: c.name,
          description: c.description,
          criteriaScore: c.criteriaScore,
          validity: c.validity,
          reliability: c.reliability,
          linkage: c.linkage,
          importance: c.importance,
          url: c.url ?? null,
        })),
      },
      mediaResources: {
        create: data.mediaResources.map((m) => ({
          title: m.title,
          medium: m.medium,
          biasOrTone: m.biasOrTone,
          positivity: m.positivity,
          magnitude: m.magnitude,
          escalation: m.escalation,
          keyInsight: m.keyInsight,
          url: m.url ?? null,
        })),
      },
      relatedTopics: {
        create: data.relatedTopics.map((r) => ({
          relationType: r.relationType,
          relatedTitle: r.relatedTitle,
          relatedSlug: r.relatedSlug ?? null,
          relatedUrl: r.relatedUrl ?? null,
        })),
      },
    },
  });

  let full = await db.debateTopic.findUnique({
    where: { slug: created.slug },
    include: FULL_INCLUDE,
  });

  // Resolve authoring-time evidenceIndex pointers now that ledger rows have ids.
  const links = data.positions.flatMap((p) => {
    if (p.evidenceIndex === undefined) return [];
    const target = full.evidenceItems[p.evidenceIndex];
    return target ? [{ positionScore: p.positionScore, evidenceId: target.id }] : [];
  });
  if (links.length > 0) {
    await Promise.all(
      links.map((link) =>
        db.debatePosition.updateMany({
          where: { topicId: full.id, positionScore: link.positionScore },
          data: { evidenceId: link.evidenceId },
        })
      )
    );
    full = await db.debateTopic.findUnique({
      where: { slug: created.slug },
      include: FULL_INCLUDE,
    });
  }

  return mapTopicFromDb(full);
}
