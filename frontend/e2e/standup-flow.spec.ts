import { expect, test } from "@playwright/test";

test.describe("PM Tool standup flow", () => {
  test("demo admin loads sample standup, approves a proposal and sees the Kanban board", async ({
    page,
  }) => {
    // 1. Demo Admin login (1-click)
    await page.goto("/login");
    await page.getByRole("button", { name: "1-Click Demo Admin Login" }).click();
    await expect(page).not.toHaveURL(/\/login/);
    await expect(page.getByRole("link", { name: "AI Standups" })).toBeVisible();

    // 2. Load the sample standup transcript
    await page.getByRole("link", { name: "AI Standups" }).click();
    await expect(page).toHaveURL(/\/transcripts/);
    await page.getByRole("button", { name: "Load Sample Standup" }).click();
    await expect(page.getByLabel(/Transcript/)).toHaveValue(/TEL-1/);

    // 3. Submit for AI extraction
    const extractButton = page.getByRole("button", { name: "Extract AI Proposals" });
    await expect(extractButton).toBeEnabled();
    await extractButton.click();

    // 4. Approve the first pending proposal
    const approveButton = page.getByRole("button", { name: "Approve & Apply" }).first();
    await expect(approveButton).toBeVisible();
    await approveButton.click();
    await expect(page.getByRole("heading", { name: "Recently Reviewed" })).toBeVisible();

    // 5. Verify the Kanban board renders all columns with seeded tasks
    await page.getByRole("link", { name: "Kanban Board" }).click();
    await expect(page).toHaveURL(/\/board/);
    await expect(page.getByRole("heading", { name: /Kanban Board/ })).toBeVisible();
    for (const column of ["To Do", "In Progress", "Blocked", "Done"]) {
      await expect(page.getByRole("heading", { name: column, exact: true })).toBeVisible();
    }
    await expect(page.getByText("TEL-1", { exact: true }).first()).toBeVisible();
  });
});
