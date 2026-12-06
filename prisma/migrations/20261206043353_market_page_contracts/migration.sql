-- AlterTable
ALTER TABLE "MarketContract" ADD COLUMN "pageKey" TEXT;
ALTER TABLE "MarketContract" ADD COLUMN "pageStatement" TEXT;

-- RedefineTables
PRAGMA defer_foreign_keys=ON;
PRAGMA foreign_keys=OFF;
CREATE TABLE "new_EpochSnapshot" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "beliefId" INTEGER,
    "pageKey" TEXT,
    "epoch" TEXT NOT NULL,
    "truthScore" REAL NOT NULL,
    "algorithmVersion" TEXT NOT NULL,
    "graphArchive" TEXT NOT NULL,
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT "EpochSnapshot_beliefId_fkey" FOREIGN KEY ("beliefId") REFERENCES "Belief" ("id") ON DELETE RESTRICT ON UPDATE CASCADE
);
INSERT INTO "new_EpochSnapshot" ("algorithmVersion", "beliefId", "createdAt", "epoch", "graphArchive", "id", "truthScore") SELECT "algorithmVersion", "beliefId", "createdAt", "epoch", "graphArchive", "id", "truthScore" FROM "EpochSnapshot";
DROP TABLE "EpochSnapshot";
ALTER TABLE "new_EpochSnapshot" RENAME TO "EpochSnapshot";
CREATE INDEX "EpochSnapshot_epoch_idx" ON "EpochSnapshot"("epoch");
CREATE UNIQUE INDEX "EpochSnapshot_beliefId_epoch_key" ON "EpochSnapshot"("beliefId", "epoch");
CREATE UNIQUE INDEX "EpochSnapshot_pageKey_epoch_key" ON "EpochSnapshot"("pageKey", "epoch");
PRAGMA foreign_keys=ON;
PRAGMA defer_foreign_keys=OFF;

-- CreateIndex
CREATE INDEX "MarketContract_pageKey_idx" ON "MarketContract"("pageKey");
