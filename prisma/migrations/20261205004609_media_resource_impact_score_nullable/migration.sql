-- RedefineTables
PRAGMA defer_foreign_keys=ON;
PRAGMA foreign_keys=OFF;
CREATE TABLE "new_MediaResource" (
    "id" INTEGER NOT NULL PRIMARY KEY AUTOINCREMENT,
    "beliefId" INTEGER NOT NULL,
    "side" TEXT NOT NULL,
    "mediaType" TEXT NOT NULL,
    "title" TEXT NOT NULL,
    "author" TEXT,
    "url" TEXT,
    "year" INTEGER,
    "truthScore" REAL NOT NULL DEFAULT 0.5,
    "genreScore" REAL NOT NULL DEFAULT 0.5,
    "genreType" TEXT NOT NULL DEFAULT 'unknown',
    "reliabilityTier" TEXT NOT NULL DEFAULT 'T3',
    "qualityScore" REAL NOT NULL DEFAULT 0.5,
    "linkageScore" REAL NOT NULL DEFAULT 0.5,
    "impactScore" REAL,
    "reach" INTEGER NOT NULL DEFAULT 0,
    "directnessOfAdvocacy" INTEGER NOT NULL DEFAULT 50,
    "howItArgues" TEXT,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "MediaResource_beliefId_fkey" FOREIGN KEY ("beliefId") REFERENCES "Belief" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);
INSERT INTO "new_MediaResource" ("author", "beliefId", "createdAt", "directnessOfAdvocacy", "genreScore", "genreType", "howItArgues", "id", "impactScore", "linkageScore", "mediaType", "qualityScore", "reach", "reliabilityTier", "side", "title", "truthScore", "url", "year") SELECT "author", "beliefId", "createdAt", "directnessOfAdvocacy", "genreScore", "genreType", "howItArgues", "id", "impactScore", "linkageScore", "mediaType", "qualityScore", "reach", "reliabilityTier", "side", "title", "truthScore", "url", "year" FROM "MediaResource";
DROP TABLE "MediaResource";
ALTER TABLE "new_MediaResource" RENAME TO "MediaResource";
CREATE INDEX "MediaResource_beliefId_idx" ON "MediaResource"("beliefId");
CREATE INDEX "MediaResource_mediaType_idx" ON "MediaResource"("mediaType");
CREATE INDEX "MediaResource_qualityScore_idx" ON "MediaResource"("qualityScore");
CREATE INDEX "MediaResource_reach_idx" ON "MediaResource"("reach");
PRAGMA foreign_keys=ON;
PRAGMA defer_foreign_keys=OFF;

