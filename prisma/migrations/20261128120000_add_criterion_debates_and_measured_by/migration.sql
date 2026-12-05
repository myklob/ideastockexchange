-- RedefineTables
PRAGMA defer_foreign_keys=ON;
PRAGMA foreign_keys=OFF;
CREATE TABLE "new_Evidence" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "beliefId" INTEGER NOT NULL,
    "side" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "sourceUrl" TEXT,
    "evidenceType" TEXT NOT NULL DEFAULT 'T3',
    "producer" TEXT,
    "year" INTEGER,
    "bearsOnArgumentId" INTEGER,
    "sourceIndependenceWeight" REAL NOT NULL DEFAULT 0.5,
    "replicationQuantity" INTEGER NOT NULL DEFAULT 1,
    "conclusionRelevance" REAL NOT NULL DEFAULT 0.5,
    "replicationPercentage" REAL NOT NULL DEFAULT 1.0,
    "evsScore" REAL NOT NULL DEFAULT 0.0,
    "linkageScoreType" TEXT NOT NULL DEFAULT 'ECLS',
    "linkageScore" REAL NOT NULL DEFAULT 0.5,
    "impactScore" REAL NOT NULL DEFAULT 0,
    "verificationStatus" TEXT,
    "criterionId" INTEGER,
    "doi" TEXT,
    "pmid" TEXT,
    "isbn" TEXT,
    "author" TEXT,
    "publicationDate" TEXT,
    "tierClaim" TEXT,
    "tierVerified" TEXT,
    "retrievedByAgentId" TEXT,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL,
    CONSTRAINT "Evidence_beliefId_fkey" FOREIGN KEY ("beliefId") REFERENCES "Belief" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "Evidence_bearsOnArgumentId_fkey" FOREIGN KEY ("bearsOnArgumentId") REFERENCES "Argument" ("id") ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT "Evidence_criterionId_fkey" FOREIGN KEY ("criterionId") REFERENCES "ObjectiveCriteria" ("id") ON DELETE SET NULL ON UPDATE CASCADE,
    CONSTRAINT "Evidence_retrievedByAgentId_fkey" FOREIGN KEY ("retrievedByAgentId") REFERENCES "Agent" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);
INSERT INTO "new_Evidence" ("author", "bearsOnArgumentId", "beliefId", "conclusionRelevance", "createdAt", "description", "doi", "evidenceType", "evsScore", "id", "impactScore", "isbn", "linkageScore", "linkageScoreType", "pmid", "producer", "publicationDate", "replicationPercentage", "replicationQuantity", "retrievedByAgentId", "side", "sourceIndependenceWeight", "sourceUrl", "tierClaim", "tierVerified", "updatedAt", "verificationStatus", "year") SELECT "author", "bearsOnArgumentId", "beliefId", "conclusionRelevance", "createdAt", "description", "doi", "evidenceType", "evsScore", "id", "impactScore", "isbn", "linkageScore", "linkageScoreType", "pmid", "producer", "publicationDate", "replicationPercentage", "replicationQuantity", "retrievedByAgentId", "side", "sourceIndependenceWeight", "sourceUrl", "tierClaim", "tierVerified", "updatedAt", "verificationStatus", "year" FROM "Evidence";
DROP TABLE "Evidence";
ALTER TABLE "new_Evidence" RENAME TO "Evidence";
CREATE INDEX "Evidence_retrievedByAgentId_idx" ON "Evidence"("retrievedByAgentId");
CREATE TABLE "new_ObjectiveCriteria" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "beliefId" INTEGER NOT NULL,
    "description" TEXT NOT NULL,
    "validityScore" REAL NOT NULL DEFAULT 0.5,
    "reliabilityScore" REAL NOT NULL DEFAULT 0.5,
    "independenceScore" REAL NOT NULL DEFAULT 0.5,
    "linkageScore" REAL NOT NULL DEFAULT 0.5,
    "criteriaType" TEXT,
    "totalScore" REAL NOT NULL DEFAULT 0,
    "criterionBeliefId" INTEGER,
    "howToMeasure" TEXT,
    "currentStatus" TEXT,
    "target" TEXT,
    "strengthenReading" TEXT,
    "weakenReading" TEXT,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "ObjectiveCriteria_beliefId_fkey" FOREIGN KEY ("beliefId") REFERENCES "Belief" ("id") ON DELETE RESTRICT ON UPDATE CASCADE,
    CONSTRAINT "ObjectiveCriteria_criterionBeliefId_fkey" FOREIGN KEY ("criterionBeliefId") REFERENCES "Belief" ("id") ON DELETE SET NULL ON UPDATE CASCADE
);
INSERT INTO "new_ObjectiveCriteria" ("beliefId", "createdAt", "criteriaType", "currentStatus", "description", "howToMeasure", "id", "independenceScore", "linkageScore", "reliabilityScore", "strengthenReading", "target", "totalScore", "validityScore", "weakenReading") SELECT "beliefId", "createdAt", "criteriaType", "currentStatus", "description", "howToMeasure", "id", "independenceScore", "linkageScore", "reliabilityScore", "strengthenReading", "target", "totalScore", "validityScore", "weakenReading" FROM "ObjectiveCriteria";
DROP TABLE "ObjectiveCriteria";
ALTER TABLE "new_ObjectiveCriteria" RENAME TO "ObjectiveCriteria";
CREATE INDEX "ObjectiveCriteria_criterionBeliefId_idx" ON "ObjectiveCriteria"("criterionBeliefId");
PRAGMA foreign_keys=ON;
PRAGMA defer_foreign_keys=OFF;

