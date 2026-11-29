import assert from "node:assert/strict";
import { chromium } from "@playwright/test";

import {
  assertNoExternalRequests,
  createLocalContext,
  requireEnvironment,
} from "./browser-support.mjs";

const baseUrl = requireEnvironment("NULDL_LIVE_SERVER_URL");
const externalRequests = [];
const pageErrors = [];
const browser = await chromium.launch({ headless: true });

const assertLayout = async (page, label) => {
  assert.equal(
    await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1),
    true,
    `${label} must not overflow horizontally.`,
  );
  const clipped = await page.locator("h1, h2, p, li, .button").evaluateAll(
    (elements) =>
      elements
        .filter((element) => {
          if (!element.checkVisibility()) return false;
          const rectangle = element.getBoundingClientRect();
          return (
            rectangle.width <= 0 ||
            rectangle.height <= 0 ||
            rectangle.left < -1 ||
            rectangle.right > innerWidth + 1
          );
        })
        .map((element) => element.textContent.trim()),
  );
  assert.deepEqual(clipped, [], `${label} content must remain readable.`);
};

try {
  const desktopContext = await createLocalContext(
    browser,
    baseUrl,
    { viewport: { width: 1440, height: 900 } },
    externalRequests,
  );
  const desktopPage = await desktopContext.newPage();
  desktopPage.on("pageerror", (error) => pageErrors.push(error.message));
  await desktopPage.goto(`${baseUrl}/beginners-safety/`);
  const noticeAction = desktopPage
    .locator(".risk-panel")
    .getByRole("link", {
      name: "Read the Risk Notice",
      exact: true,
    });
  const panelAlignment = await noticeAction.evaluate((element) => {
    const panel = element.closest(".risk-panel");
    const contentLeft =
      panel.getBoundingClientRect().left +
      Number.parseFloat(getComputedStyle(panel).borderLeftWidth) +
      Number.parseFloat(getComputedStyle(panel).paddingLeft);
    const paragraph = panel.querySelector("p").getBoundingClientRect();
    const action = element.getBoundingClientRect();
    return { offset: Math.abs(action.left - contentLeft), below: action.top >= paragraph.bottom };
  });
  assert.ok(
    panelAlignment.offset <= 1 && panelAlignment.below,
    `Risk Notice action must sit left-aligned under the risk text: ${JSON.stringify(panelAlignment)}`,
  );
  await noticeAction.focus();
  await desktopPage.keyboard.press("Enter");
  await desktopPage.waitForURL("**/risk-notice/");
  await desktopPage
    .getByRole("heading", { level: 1, name: "Armwrestling Activity Risk Notice" })
    .waitFor();
  assert.equal(
    await desktopPage.locator('meta[name="robots"]').getAttribute("content"),
    "index, follow",
  );
  assert.equal(await desktopPage.getByText(/DRAFT/).count(), 0);
  // The panel keeps a readable line length on wide screens.
  const panelWidth = await desktopPage
    .locator(".risk-notice-page .risk-panel")
    .evaluate((element) => element.getBoundingClientRect().width);
  assert.ok(panelWidth <= 48 * 16 + 1, `Risk Notice panel is ${panelWidth}px wide.`);
  await assertLayout(desktopPage, "Desktop Risk Notice");
  await desktopContext.close();

  const mobileContext = await createLocalContext(
    browser,
    baseUrl,
    { viewport: { width: 390, height: 844 } },
    externalRequests,
  );
  const mobilePage = await mobileContext.newPage();
  mobilePage.on("pageerror", (error) => pageErrors.push(error.message));
  await mobilePage.goto(`${baseUrl}/risk-notice/`);
  await mobilePage
    .getByText(
      "You will also be asked to sign the participant acknowledgement on site before taking part.",
      { exact: true },
    )
    .waitFor();
  await assertLayout(mobilePage, "Mobile Risk Notice");
  await mobileContext.close();

  const noJsContext = await createLocalContext(
    browser,
    baseUrl,
    {
      javaScriptEnabled: false,
      viewport: { width: 390, height: 844 },
    },
    externalRequests,
  );
  const noJsPage = await noJsContext.newPage();
  await noJsPage.goto(`${baseUrl}/risk-notice/`);
  await noJsPage
    .getByRole("heading", { level: 1, name: "Armwrestling Activity Risk Notice" })
    .waitFor();
  await assertLayout(noJsPage, "No-JavaScript Risk Notice");
  await noJsContext.close();

  assert.deepEqual(pageErrors, [], `Browser page errors: ${pageErrors.join(", ")}`);
  assertNoExternalRequests(externalRequests);
} finally {
  await browser.close();
}
