import { prisma } from '@/lib/prisma'
import { marketJson, marketErrorResponse } from '@/lib/markets/api'
import { quoteContract, forecastForContract, currentContractScore } from '@/lib/markets/service'
import { PAGE_ENGINE_VERSION, SCORING_ALGORITHM_VERSION } from '@/lib/markets/engine'

export async function GET(
  _request: Request,
  { params }: { params: Promise<{ id: string }> },
) {
  const { id } = await params
  const contract = await prisma.marketContract.findUnique({
    where: { id },
    include: {
      belief: { select: { id: true, slug: true, statement: true } },
      orders: {
        where: { status: { in: ['OPEN', 'PARTIAL'] } },
        orderBy: { limitPrice: 'desc' },
      },
      flags: true,
    },
  })
  if (!contract) return marketJson({ error: 'Contract not found.' }, { status: 404 })

  try {
    const quote = await quoteContract(prisma, contract)
    const forecastYes = await forecastForContract(prisma, contract)
    const currentScore = await currentContractScore(prisma, contract)
    return marketJson({
      contract,
      quote,
      currentScore,
      algorithmVersion: contract.pageKey !== null ? PAGE_ENGINE_VERSION : SCORING_ALGORITHM_VERSION,
      forecastYes,
      divergence: forecastYes === null ? null : quote.priceYes - forecastYes,
    })
  } catch (error) {
    return marketErrorResponse(error)
  }
}
