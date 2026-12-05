-- RedefineTables
PRAGMA defer_foreign_keys=ON;
PRAGMA foreign_keys=OFF;
CREATE TABLE "new_CBAAnalysis" (
    "id" TEXT NOT NULL PRIMARY KEY,
    "title" TEXT NOT NULL,
    "description" TEXT NOT NULL,
    "status" TEXT NOT NULL DEFAULT 'active',
    "totalExpectedBenefits" REAL NOT NULL DEFAULT 0,
    "totalExpectedCosts" REAL NOT NULL DEFAULT 0,
    "netExpectedValue" REAL NOT NULL DEFAULT 0,
    "verdict" TEXT NOT NULL DEFAULT 'uncertain',
    "confidence" REAL NOT NULL DEFAULT 0.3,
    "payload" TEXT NOT NULL DEFAULT '',
    "createdAt" DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
    "updatedAt" DATETIME NOT NULL
);
INSERT INTO "new_CBAAnalysis" ("confidence", "createdAt", "description", "id", "netExpectedValue", "status", "title", "totalExpectedBenefits", "totalExpectedCosts", "updatedAt", "verdict") SELECT "confidence", "createdAt", "description", "id", "netExpectedValue", "status", "title", "totalExpectedBenefits", "totalExpectedCosts", "updatedAt", "verdict" FROM "CBAAnalysis";
DROP TABLE "CBAAnalysis";
ALTER TABLE "new_CBAAnalysis" RENAME TO "CBAAnalysis";
PRAGMA foreign_keys=ON;
PRAGMA defer_foreign_keys=OFF;

