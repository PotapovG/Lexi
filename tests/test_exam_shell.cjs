/* Narrow integration canary against the real Lexi index/app/server and external media.
 * No mocked learner API, LexiApp replacement, submitted exam, microphone or paid job.
 * Run only against a disposable loopback server:
 *   LEXI_EXAM_SHELL_DISPOSABLE=1 LEXI_BASE_URL=http://127.0.0.1:18560 \
 *     node tests/test_exam_shell.cjs
 * Server requirements: temporary GREEK_DB/GREEK_PEPPER, LEXI_AI_STAGE=disabled,
 * LEXI_EXAM_STAGE=enabled, LEXI_EXAM_SPEECH_VALIDATED=0, a dummy LEXI_OPENAI_API_KEY,
 * and LEXI_EXAM_MEDIA_ROOT containing all manifest-verified media read-only.
 * Run the server/browser in a network-none container. Optional LEXI_ARTIFACT_DIR
 * saves masked screenshots; access codes, synthetic account names and cookies
 * are never logged or written by this test.
 */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("playwright");

const baseURL = new URL(process.env.LEXI_BASE_URL || "http://127.0.0.1:18560");
assert.ok(["localhost", "127.0.0.1", "[::1]"].includes(baseURL.hostname),
  "Exam shell canary requires a disposable loopback server.");
assert.equal(process.env.LEXI_EXAM_SHELL_DISPOSABLE, "1",
  "Set LEXI_EXAM_SHELL_DISPOSABLE=1 for the isolated synthetic test server.");
assert.ok(["http:", "https:"].includes(baseURL.protocol) && baseURL.pathname === "/" &&
  !baseURL.username && !baseURL.password && !baseURL.search && !baseURL.hash,
  "LEXI_BASE_URL must be a plain loopback origin.");
const base = baseURL.origin;
const artifactDir = process.env.LEXI_ARTIFACT_DIR;
const nickname = "Exam shell " + Date.now().toString(36);
const redact = value => String(value).replaceAll(nickname, "[synthetic account]")
  .replace(/\b\d{8}\b/g, "[redacted code]");
const by = (page, key) => page.locator('[data-exam="' + key + '"]');
const appPath = url => new URL(url).pathname.replace(/^\/greek(?=\/)/, "");
function examAction(request) {
  if (request.method() !== "POST" || appPath(request.url()) !== "/api/exam") return null;
  try { return request.postDataJSON(); } catch { return null; }
}
const examResponse = (response, action) => examAction(response.request())?.action === action;
const catalogResponse = response => response.request().method() === "GET" &&
  appPath(response.url()) === "/api/exam" && !new URL(response.url()).search;

(async () => {
  const browser = await chromium.launch({headless: true, args: ["--no-sandbox"]});
  const context = await browser.newContext({
    viewport: {width: 1280, height: 900}, locale: "en", colorScheme: "light",
    reducedMotion: "reduce", serviceWorkers: "block"
  });
  const page = await context.newPage();
  page.setDefaultTimeout(15000);
  const errors = [], blocked = [], writes = [];
  let owner = null;
  page.on("pageerror", error => errors.push(redact(error.message)));

  // This guard only aborts forbidden actions. All tested app/API/media responses
  // come unchanged from the real isolated server.
  await context.route("**/*", async route => {
    const request = route.request(), url = new URL(request.url());
    if (url.origin !== base) {
      blocked.push("external request");
      await route.abort("blockedbyclient");
      return;
    }
    const endpoint = appPath(url.href);
    if (request.method() === "POST" &&
        (endpoint.startsWith("/api/ai") || endpoint.startsWith("/api/exam"))) {
      const body = examAction(request);
      if (endpoint !== "/api/exam" || !["start", "save", "listen_start"].includes(body?.action)) {
        blocked.push("paid, microphone or unsupported exam action");
        await route.abort("blockedbyclient");
        return;
      }
      writes.push({action: body.action, correctOwner: request.headers()["x-lexi-owner"] === owner});
    }
    await route.continue();
  });

  async function shot(name, fullPage = true) {
    if (!artifactDir) return;
    fs.mkdirSync(artifactDir, {recursive: true});
    await page.screenshot({
      path: path.join(artifactDir, name + ".png"), fullPage,
      mask: [page.locator("#auth-created-code:visible,#account-code:visible,#auth-input-code:visible," +
        "#auth-name:visible,#student-nickname:visible,#account-nickname:visible")]
    });
  }
  async function go(index) {
    await by(page, "step-" + index).click();
    await page.locator('[data-exam-task="' + index + '"]').waitFor({state: "visible"});
  }
  async function saveChange(change, expected) {
    const responsePromise = page.waitForResponse(response =>
      examResponse(response, "save") && expected(examAction(response.request())));
    await change();
    const response = await responsePromise;
    assert.equal(response.status(), 200, "Draft save reaches the real server successfully.");
    const run = await response.json();
    assert.ok(expected(run), "Server returns the newly saved draft.");
    await page.waitForFunction(() => {
      const raw = sessionStorage.getItem("lexi-exam-draft-v2");
      return raw && JSON.parse(raw).dirty === false;
    });
    return run;
  }
  async function readRun(id) {
    return page.evaluate(runId => window.LexiApp.api("exam?runId=" + encodeURIComponent(runId)), id);
  }
  async function checkMedia(url, type) {
    const head = await context.request.head(url);
    assert.equal(head.status(), 200, "Real media HEAD succeeds.");
    const size = Number(head.headers()["content-length"]);
    assert.ok(Number.isInteger(size) && size > 64, "Media has a nonempty declared length.");
    assert.ok(head.headers()["content-type"].startsWith(type), "Media MIME is correct.");
    assert.equal(head.headers()["accept-ranges"], "bytes");
    assert.match(head.headers().etag, /^"[a-f0-9]{64}"$/);
    assert.equal((await head.body()).length, 0, "HEAD sends no media body.");
    const range = await context.request.get(url, {headers: {Range: "bytes=0-63"}});
    assert.equal(range.status(), 206, "Real media supports byte Range.");
    assert.equal(range.headers()["content-range"], "bytes 0-63/" + size);
    assert.equal((await range.body()).length, 64);
    if (type === "image/png") {
      assert.equal((await range.body()).subarray(0, 8).toString("hex"), "89504e470d0a1a0a");
    }
  }

  try {
    await page.goto(base + "/greek/?exam=a1-01");
    await page.locator("#auth-gate").waitFor({state: "visible"});
    assert.equal(await page.locator("#exam-view").isVisible(), false,
      "An anonymous deep link preserves the real authentication gate.");
    assert.equal(new URL(page.url()).searchParams.get("exam"), "a1-01");
    assert.equal(await page.locator('script[src*="/app.js"]').count(), 1,
      "The actual application shell is loaded.");
    await page.locator("#auth-lang").selectOption("en");
    await page.locator("#auth-name").fill(nickname);
    await page.locator("#auth-submit").click();
    await page.locator("#auth-success").waitFor({state: "visible"});
    const loginCatalog = page.waitForResponse(catalogResponse);
    await page.locator("#auth-enter").click();
    await page.waitForFunction(() => window.LexiApp?.loggedIn() &&
      !document.querySelector(".site").inert && !document.querySelector("#exam-view").hidden);
    await page.locator(".exam-paper-card").first().waitFor();
    const catalogHTTP = await loginCatalog;
    assert.equal(catalogHTTP.status(), 200);
    const catalog = await catalogHTTP.json();
    assert.equal(catalog.capabilities.enabled, true,
      "The isolated exam gate is enabled with the dummy server credential.");
    assert.equal(catalog.capabilities.audio, false,
      "Speech validation remains disabled for this shell-only canary.");
    assert.equal(catalog.capabilities.mediaReady, true, "All external exam media is ready.");
    assert.equal(catalog.capabilities.media.audio, 160);
    assert.equal(catalog.capabilities.media.images, 4);
    assert.equal(catalog.papers.length, 20);
    assert.ok(catalog.papers.every(paper => paper.mediaReady), "Every paper has verified media.");
    assert.equal(catalog.runs.length, 0, "The synthetic account begins without an attempt.");
    assert.equal(await page.locator(".exam-paper-card").count(), 20);
    assert.equal(await page.locator(".exam-paper-selected").count(), 1);
    assert.equal(await page.locator('.exam-paper-selected [data-exam="start-a1-01"]').count(), 1);
    assert.equal(await by(page, "start-a1-01").isEnabled(), true);
    owner = await page.evaluate(() => window.LexiApp.accountKey());
    assert.ok(typeof owner === "string" && /^[a-f0-9]{32}$/.test(owner));

    await page.locator("#additional-modes > summary").click();
    await page.locator('.tabs .tab[data-page="vocab"]').click();
    await page.locator("#vocab-view").waitFor({state: "visible"});
    await page.locator("#additional-modes > summary").focus();
    await page.keyboard.press("Enter");
    await page.locator('#additional-modes [data-page="exam"]').click();
    await page.locator("#exam-view").waitFor({state: "visible"});
    await page.locator(".exam-paper-card").first().waitFor();
    assert.equal(await page.locator(".exam-paper-card").count(), 20,
      "The real More menu reopens the complete exam catalog.");
    assert.equal(await page.locator("#additional-modes").evaluate(el => el.open), false);
    assert.equal(await page.locator('[data-page="exam"]').getAttribute("aria-current"), "page");
    await shot("exam-shell-catalog");

    const startHTTP = page.waitForResponse(response => examResponse(response, "start"));
    await by(page, "start-a1-01").click();
    const started = await startHTTP;
    assert.equal(started.status(), 200);
    const run = await started.json(), paper = run.paper;
    const expectedAnswers = {};
    assert.equal(run.status, "active");
    assert.deepEqual(run.jobs, []);
    await page.locator('[data-exam-task="0"]').waitFor({state: "visible"});
    assert.equal(await page.locator(".exam-step-nav button").count(), 8);

    const audio = page.locator("#exam-view audio");
    assert.equal(await audio.count(), 1);
    assert.equal(await audio.getAttribute("controls"), null);
    const firstTask = paper.listening[0], firstPlay = by(page, "listen-" + firstTask.id);
    await firstPlay.click();
    await page.waitForFunction(() => {
      const element = document.querySelector("#exam-view audio");
      return element && !element.error && Number.isFinite(element.duration) &&
        element.duration > 0 && element.currentTime > .55 && element.readyState >= 2;
    });
    await firstPlay.click();
    assert.equal((await readRun(run.id)).listening[firstTask.id].used, 1);
    const pausedAt = await audio.evaluate(element => element.currentTime);
    for (let reloads = 0; reloads < 2; reloads++) {
      await page.reload();
      await page.locator(".exam-paper-card").first().waitFor();
      await by(page, "resume-" + run.id).click();
      await page.locator('[data-exam-task="0"]').waitFor({state: "visible"});
    }
    await audio.evaluate(element => {
      window.shellResumeAt = null;
      element.addEventListener("playing", () => { window.shellResumeAt = element.currentTime; }, {once: true});
    });
    await firstPlay.click();
    await page.waitForFunction(() => window.shellResumeAt !== null);
    assert.ok(await page.evaluate(() => window.shellResumeAt) >= pausedAt - .1,
      "Two reloads before pressing Play preserve the real MP3 offset.");
    assert.equal((await readRun(run.id)).listening[firstTask.id].used, 1, "Pause/resume uses one server permit.");
    const failedAt = await audio.evaluate(element => {
      element.pause();
      element.dispatchEvent(new Event("error"));
      window.shellRetryAt = null;
      element.addEventListener("playing", () => { window.shellRetryAt = element.currentTime; }, {once: true});
      return element.currentTime;
    });
    await firstPlay.click();
    await page.waitForFunction(() => window.shellRetryAt !== null);
    assert.ok(await page.evaluate(() => window.shellRetryAt) >= failedAt - .1,
      "Media-error retry preserves the already-heard position in a real MP3.");
    assert.equal((await readRun(run.id)).listening[firstTask.id].used, 1, "Media retry reuses the permitted play.");
    for (let used = 1; used <= 3; used++) {
      if (used > 1) {
        await firstPlay.click();
        await page.waitForFunction(() => !document.querySelector("#exam-view audio").paused);
      }
      // Accelerate only the test's clock; the learner control has no seek input.
      await audio.evaluate(element => { element.currentTime = Math.max(0, element.duration - .12); });
      await page.waitForFunction(() => document.querySelector("#exam-view audio").ended);
      assert.equal((await readRun(run.id)).listening[firstTask.id].used, used);
    }
    assert.equal(await firstPlay.isDisabled(), true, "The real server's third permit exhausts the player.");
    assert.equal(await page.locator(".exam-audio-error").isVisible(), false);
    const audioIds = paper.listening.map(task => task.audioId);
    assert.equal(new Set(audioIds).size, 3);
    for (const id of audioIds) {
      await checkMedia(base + "/greek/exam-media/" + encodeURIComponent(id) + ".mp3", "audio/mpeg");
    }
    await page.setViewportSize({width: 360, height: 800});
    assert.equal(await page.locator(".exam-matrix-scroll").count(), 0);
    const factChoices = await page.locator(".exam-fact-choice").evaluateAll(nodes => nodes.map(node => {
      const rect = node.getBoundingClientRect(); return {height: rect.height, width: rect.width};
    }));
    assert.ok(factChoices.every(rect => rect.height >= 48 && rect.width >= 90), "Real mobile named choices are usable tap targets.");
    await page.setViewportSize({width: 320, height: 844});
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot("exam-shell-mobile-facts");

    for (const step of [0, 1]) {
      if (step) await go(step);
      assert.equal(await page.locator("#exam-view audio").count(), 1);
      const task = paper.listening[step], fact = task.facts[0], value = task.speakers[0].id;
      expectedAnswers[fact.id] = value;
      await saveChange(() => page.locator('[data-answer="' + fact.id + '"][value="' + value + '"]').check(),
        state => state.answers[fact.id] === value);
    }

    await go(2);
    assert.equal(await page.locator(".exam-picture").count(), 8);
    assert.equal(await page.locator(".exam-picture-question").count(), 5);
    assert.equal(await page.locator("#exam-view audio").count(), 1);
    await page.waitForFunction(() =>
      document.querySelector(".exam-picture-grid")?.getAttribute("aria-busy") === "false");
    assert.equal(await page.locator(".exam-image-error").isVisible(), false,
      "The actual PNG atlas decodes successfully in the browser.");
    const atlas = base + "/greek/exam-assets/" + encodeURIComponent(paper.listening[2].atlas) + ".png";
    await checkMedia(atlas, "image/png");
    const picture = paper.listening[2].questions[0], image = paper.listening[2].items[0];
    expectedAnswers[picture.id] = image.id;
    await saveChange(() => page.locator('.exam-picture:has([data-answer="' + picture.id + '"][value="' + image.id + '"])').click(),
      state => state.answers[picture.id] === image.id);
    for (const width of [320, 360, 390]) {
      await page.setViewportSize({width, height: 844});
      const layout = await page.locator(".exam-picture").evaluateAll(nodes => nodes.map(node => {
        const rect = node.getBoundingClientRect(); return {x: Math.round(rect.x), width: rect.width};
      }));
      assert.equal(new Set(layout.map(rect => rect.x)).size, 2);
      assert.ok(layout.every(rect => rect.width >= 110));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), true);
    }
    await page.setViewportSize({width: 320, height: 844});
    await page.evaluate(() => window.scrollTo(0, 0));
    const pictureSpacing = await page.locator(".exam-picture-workspace").evaluate(workspace => {
      const player = document.querySelector(".exam-listening-player");
      return workspace.getBoundingClientRect().top - player.getBoundingClientRect().bottom;
    });
    assert.ok(pictureSpacing >= 0 && pictureSpacing < 32, "Picture workspace follows audio without excess spacing.");
    await shot("exam-shell-mobile-pictures");
    const picture2 = paper.listening[2].questions[1], image2 = paper.listening[2].items[7];
    expectedAnswers[picture2.id] = image2.id;
    await by(page, "picture-question-1").click();
    await saveChange(() => page.locator('.exam-picture:has([data-answer="' + picture2.id + '"][value="' + image2.id + '"])').click(),
      state => state.answers[picture2.id] === image2.id);
    await page.locator(".exam-picture").nth(5).scrollIntoViewIfNeeded();
    assert.equal(await page.locator(".exam-picture-dock").evaluate(node => {
      const rect = node.getBoundingClientRect();
      return rect.top >= 0 && rect.bottom <= innerHeight;
    }), true, "Active description and selected thumbnails stay reachable while scrolling pictures.");
    await shot("exam-shell-mobile-pictures-scroll", false);

    await go(3);
    assert.equal(await page.locator(".exam-profile").count(), paper.reading[0].people.length);
    assert.ok(paper.reading[0].people.length >= 5);
    const readingFact = paper.reading[0].facts[0], reader = paper.reading[0].people[0];
    expectedAnswers[readingFact.id] = reader.id;
    await saveChange(() => page.locator('[data-answer="' + readingFact.id + '"][value="' + reader.id + '"]').check(),
      state => state.answers[readingFact.id] === reader.id);

    await go(4);
    const cloze = paper.reading[1], gaps = page.locator(".exam-cloze select");
    assert.equal(await gaps.count(), cloze.gaps.length);
    assert.ok(cloze.options.length > cloze.gaps.length, "The real cloze includes distractors.");
    assert.equal(await page.locator(".exam-instruction[lang=el]").innerText(), cloze.instruction);
    const firstGap = gaps.nth(0), secondGap = gaps.nth(1);
    const gapId1 = await firstGap.getAttribute("data-answer"), gapId2 = await secondGap.getAttribute("data-answer");
    const option1 = cloze.options[0].id, option2 = cloze.options[1].id;
    expectedAnswers[gapId1] = option1;
    expectedAnswers[gapId2] = option2;
    await saveChange(async () => {
      await firstGap.selectOption(option1);
      assert.equal(await secondGap.locator('option[value="' + option1 + '"]').isDisabled(), true);
      await secondGap.selectOption(option2);
    }, state => state.answers[gapId1] === option1 && state.answers[gapId2] === option2);

    await go(5);
    const essayPrefix = "Οι φίλοι μου μιλούν ελληνικά ";
    const essay1 = essayPrefix + "καλά";
    await saveChange(async () => {
      const field = page.locator("#exam-essay");
      await field.fill(essayPrefix);
      await field.evaluate(element => {
        element.focus();
        element.setSelectionRange(element.value.length, element.value.length);
      });
      const keyboard = page.locator("#exam-essay + .greek-input");
      await keyboard.locator(".greek-input-toggle").click();
      await keyboard.locator(".greek-input-panel").waitFor({state: "visible"});
      for (const letter of ["κ", "α", "λ", "ά"]) {
        await keyboard.locator('[data-letter="' + letter + '"]').click();
      }
      assert.equal(await field.inputValue(), essay1,
        "The shared real Greek keyboard updates the exam essay and emits input.");
    }, state => state.essays.writing1 === essay1);

    await go(6);
    const essay2 = "Το πρωί πίνω καφέ στο σπίτι. Μετά πηγαίνω στο μάθημα ελληνικών.";
    await saveChange(() => page.locator("#exam-essay").fill(essay2),
      state => state.essays.writing2 === essay2);
    const saved = await readRun(run.id);
    assert.deepEqual(saved.answers, expectedAnswers);
    assert.deepEqual(saved.essays, {writing1: essay1, writing2: essay2});
    assert.deepEqual(saved.jobs, []);
    assert.equal(saved.speaking.turn, 0);
    assert.equal(saved.result, null);

    await go(7);
    assert.equal(await page.locator(".exam-transcript-editor,#exam-transcript").count(), 0);
    assert.equal(await by(page, "confirm-transcript").count(), 0);
    assert.equal(await page.locator(".exam-dialogue-prompt").count(), 1);
    assert.equal(saved.speaking.totalTurns, 7);
    assert.equal(saved.speaking.phase, "conversation");
    await page.setViewportSize({width: 320, height: 844});
    await page.evaluate(() => window.scrollTo(0, 0));
    await shot("exam-shell-mobile-dialogue");

    // Reload normally: pagehide intentionally preserves the current local step.
    // Clear that draft in the fresh catalog before resume to prove server persistence.
    await page.reload();
    await page.locator("#exam-view").waitFor({state: "visible"});
    await page.locator(".exam-paper-card").first().waitFor();
    assert.equal(await page.locator("#auth-gate").isVisible(), false);
    assert.equal(await page.locator(".exam-paper-card").count(), 20);
    assert.equal(await page.locator(".exam-attempt").count(), 1);
    await page.evaluate(() => sessionStorage.removeItem("lexi-exam-draft-v2"));
    await by(page, "resume-" + run.id).click();
    await page.locator('[data-exam-task="0"]').waitFor({state: "visible"});
    const firstFact = paper.listening[0].facts[0];
    assert.equal(await page.locator('[data-answer="' + firstFact.id + '"][value="' +
      expectedAnswers[firstFact.id] + '"]').isChecked(), true);
    assert.equal(await by(page, "listen-" + paper.listening[0].id).isDisabled(), true,
      "Three consumed listening permits stay exhausted after server-backed resume.");
    await go(4);
    assert.equal(await page.locator('[data-answer="' + gapId1 + '"]').inputValue(), option1);
    assert.equal(await page.locator('[data-answer="' + gapId2 + '"]').inputValue(), option2);
    await go(5);
    assert.equal(await page.locator("#exam-essay").inputValue(), essay1);
    await go(6);
    assert.equal(await page.locator("#exam-essay").inputValue(), essay2);
    assert.equal(await page.locator("#exam-essay").getAttribute("lang"), "el");
    assert.equal(await page.locator("#exam-essay").getAttribute("dir"), "ltr");
    await shot("exam-shell-drafts-restored");

    const finalRun = await readRun(run.id);
    assert.equal(finalRun.status, "active");
    assert.deepEqual(finalRun.answers, expectedAnswers);
    assert.deepEqual(finalRun.essays, {writing1: essay1, writing2: essay2});
    assert.deepEqual(finalRun.jobs, [], "Draft-only navigation creates no provider jobs.");
    assert.equal(finalRun.speaking.history.length, 0);
    assert.equal(finalRun.result, null);
    assert.equal(writes.filter(write => write.action === "start").length, 1);
    assert.ok(writes.filter(write => write.action === "save").length >= 7);
    assert.equal(writes.filter(write => write.action === "listen_start").length, 3);
    assert.ok(writes.every(write => write.correctOwner),
      "All real exam writes carry the displayed account owner.");
    assert.deepEqual(blocked, [], "No external, paid, submit or microphone request was attempted.");
    assert.deepEqual(errors, [], "The real application shell has no uncaught browser exceptions.");
    console.log("PASS: real index/app/server; auth deep link and More menu; 20 ready papers; " +
      "real MP3 playback with3durable permits andpause/resume,3audio HEAD/Range andPNG atlas; mobilefact/picturechoices320–390px; reading/cloze; Greek keyboard; " +
      "objective and two essay drafts restored from server after reload; zero provider jobs.");
  } catch (error) {
    await shot("exam-shell-failure").catch(() => {});
    throw error;
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(error => {
  console.error("FAIL: real A1 exam shell canary\n" + redact(error.stack || error.message));
  process.exitCode = 1;
});
