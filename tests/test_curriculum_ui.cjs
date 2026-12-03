/* Curriculum integration against a disposable local Lexi server.
 * One synthetic learner, real HTTP grading, no API mocks or seeded lessons.
 * Run: LEXI_BASE_URL=http://localhost:18560 node tests/test_curriculum_ui.cjs
 * Optional: LEXI_BROWSER_EXECUTABLE, LEXI_BROWSER_CHANNEL, LEXI_ARTIFACT_DIR.
 */
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const {chromium} = require("playwright");

const base = process.env.LEXI_BASE_URL || "http://localhost:18560";
assert.ok(["localhost", "127.0.0.1"].includes(new URL(base).hostname),
  "Use a disposable local server, never a deployed learner database");
const artifactDir = process.env.LEXI_ARTIFACT_DIR;
const source = JSON.parse(fs.readFileSync(path.join(__dirname,
  "../content/grammar/curriculum_late_20261203.json"), "utf8"));
const authored = new Map(source.cards.map(card => [card.id, card]));
// An active lesson intentionally keeps its source language. Separate chapter
// scopes create new localized runs without rewriting saved questions/receipts.
const cases = [["ru", 18], ["en", 19], ["zh", 17], ["ar", 16], ["es", 14], ["pt", 12]];
const privateFields = ["correct", "answer", "acceptedForms", "acceptedAnswers",
  "fullSentence", "fullTips", "fullTranslations", "clozeGreek", "clozeFormHint"];

(async () => {
  const browser = await chromium.launch({
    headless: true,
    args: ["--no-sandbox"],
    ...(process.env.LEXI_BROWSER_EXECUTABLE
      ? {executablePath: process.env.LEXI_BROWSER_EXECUTABLE}
      : process.env.LEXI_BROWSER_CHANNEL ? {channel: process.env.LEXI_BROWSER_CHANNEL} : {}),
  });
  const context = await browser.newContext({viewport: {width: 320, height: 900}});
  const page = await context.newPage();
  const errors = [], checked = [];
  let answerPosts = 0;
  page.setDefaultTimeout(15000);
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", request => {
    if (new URL(request.url()).pathname === "/greek/api/weak" && request.method() === "POST"
        && request.postDataJSON()?.action === "answer") answerPosts++;
  });
  const home = page.locator("#weak-map"), play = page.locator("#weak-play");
  const waitPost = action => page.waitForResponse(response =>
    new URL(response.url()).pathname === "/greek/api/weak"
      && response.request().method() === "POST"
      && response.request().postDataJSON()?.action === action);
  async function responseData(response) {
    assert.equal(response.status(), 200, "Real learner API request succeeds");
    return response.json();
  }
  async function read(locale) {
    return page.evaluate(async lang => {
      const response = await fetch("/greek/api/weak?lang=" + lang);
      if (!response.ok) throw new Error("Weak Points GET: " + response.status);
      return response.json();
    }, locale);
  }
  async function readyHome() {
    await home.waitFor({state: "visible"});
    await page.waitForFunction(() => !document.querySelector(".site").inert
      && !document.querySelector('#weak-map input[name="weak-skill"]')?.disabled);
  }
  async function noOverflow(label) {
    const geometry = await page.evaluate(() => {
      const width = innerWidth;
      const selectors = [".lesson-question", ".lesson-question-prompt", ".lesson-grammar-guide",
        ".lesson-answer-form", ".lesson-feedback", ".lesson-textarea"];
      const outside = selectors.flatMap(selector =>
        [...document.querySelectorAll("#weak-play " + selector)].filter(el => el.getClientRects().length)
          .map(el => ({selector, left: el.getBoundingClientRect().left, right: el.getBoundingClientRect().right}))
          .filter(rect => rect.left < -1 || rect.right > width + 1));
      return {width, scrollWidth: document.documentElement.scrollWidth, outside};
    });
    assert.equal(geometry.width, 320);
    assert.ok(geometry.scrollWidth <= 321, label + ": horizontal overflow " + JSON.stringify(geometry));
    assert.deepEqual(geometry.outside, [], label + ": controls fit the viewport");
  }
  async function screenshot(name) {
    if (!artifactDir) return;
    fs.mkdirSync(artifactDir, {recursive: true});
    await page.screenshot({path: path.join(artifactDir, "curriculum-" + name + ".png"),
      fullPage: true, mask: [page.locator("#student-nickname")]});
  }
  async function start(button) {
    const saved = waitPost("lesson_start");
    await button.click();
    const state = await responseData(await saved);
    await play.locator(".lesson-answer-form").waitFor({state: "visible"});
    return state;
  }
  async function submit(question, value) {
    const form = play.locator(".lesson-answer-form");
    if (question.typedAnswer) {
      const input = form.locator('input[type="text"]');
      assert.equal(await input.getAttribute("lang"), "el");
      assert.equal(await input.getAttribute("dir"), "ltr");
      await input.fill(value);
    } else {
      const options = form.locator('input[type="radio"]');
      const index = (await options.evaluateAll(nodes => nodes.map(node => node.value))).indexOf(value);
      assert.ok(index >= 0, "Submitted value is a real displayed option");
      await options.nth(index).check();
    }
    const saved = waitPost("answer");
    await form.locator('button[type="submit"]').click();
    const state = await responseData(await saved);
    await play.locator(".lesson-feedback").waitFor({state: "visible"});
    return state;
  }
  async function advance(state) {
    const feedback = state.feedback || state.lastReceipt?.feedback;
    const saved = waitPost("ack_feedback");
    await play.locator(".lesson-next").click();
    const next = await responseData(await saved);
    if (feedback?.lessonComplete) await play.locator(".lesson-summary").waitFor();
    else await play.locator(".lesson-answer-form").waitFor({state: "visible"});
    return next;
  }
  async function localizedText(parent, text, lang, label) {
    const element = parent.getByText(text, {exact: true});
    await element.waitFor({state: "visible"});
    assert.equal(await element.getAttribute("lang"), lang, label + ": language");
    assert.equal(await element.getAttribute("dir"), lang === "ar" ? "rtl" : "ltr", label + ": direction");
  }
  try {
    await page.goto(base + "/greek/");
    await page.locator("#auth-gate").waitFor({state: "visible"});
    await page.locator("#auth-lang").selectOption("ru");
    await page.locator("#auth-name").fill("Curriculum " + Date.now().toString(36));
    await page.locator("#auth-submit").click();
    await page.locator("#auth-enter").click();
    await page.locator("#board-map .chapter-picker").waitFor();
    await page.locator('.tabs > button[data-page="weak"]').click();
    await readyHome();
    const skillSaved = waitPost("skills");
    await home.locator('input[name="weak-skill"][value="grammar"]').check();
    await responseData(await skillSaved);
    await readyHome();

    for (const [locale, chapter] of cases) {
      await page.locator("#lang").selectOption(locale);
      await page.waitForFunction(lang => document.documentElement.lang === lang, locale);
      await readyHome();
      assert.equal(await page.locator("html").getAttribute("dir"), locale === "ar" ? "rtl" : "ltr");
      const picker = home.locator(".chapter-picker");
      await picker.locator('input[type="text"]').fill(String(chapter));
      const scopeSaved = waitPost("scope");
      await picker.locator('button[type="submit"]').click();
      let state = await responseData(await scopeSaved);
      await readyHome();
      assert.deepEqual(state.selectedChapters, [chapter]);
      assert.deepEqual(state.selectedSkills, ["grammar"]);
      const bound = state.poolSize * 8;
      const modes = new Set();
      state = await start(home.locator(".lesson-resume .primary").first());

      // Catalog order is not a fixture. Walk the finite real pool until an
      // authored choice and a typed card have both exercised the new UI.
      for (let visited = 0; modes.size < 2 && visited < bound; visited++) {
        const question = state.lesson?.question;
        assert.ok(question, locale + ": expected an unanswered real question");
        const card = authored.get(question.id);
        const mode = question.typedAnswer ? "typed" : "choice";
        if (card && !modes.has(mode)) {
          const objective = source.objectives[card.objective];
          const sentence = card.fullSentence || card.prompt.replace("___", card.correct);
          assert.equal(question.chapter, chapter);
          assert.equal(question.lang, locale, "New run uses the selected content language");
          for (const key of privateFields) assert.equal(Object.hasOwn(question, key), false, key + " is private before grading");
          assert.equal(question.grammarGuide, objective.rule[locale]);
          assert.equal(question.grammarGuideTitle, objective.titles[locale]);
          assert.equal((await read(locale)).lastReceipt, null);
          const guide = play.locator(".lesson-grammar-guide");
          assert.equal(await guide.getAttribute("lang"), locale);
          assert.equal(await guide.getAttribute("dir"), locale === "ar" ? "rtl" : "ltr");
          assert.equal(await guide.evaluate(el => el.open), false);
          assert.equal(await guide.locator("summary").innerText(), objective.titles[locale]);
          assert.equal(await guide.locator("p").isVisible(), false);
          assert.equal(await play.locator(".lesson-question-prompt").getAttribute("lang"), "el");
          assert.equal(await play.locator(".lesson-question-prompt").getAttribute("dir"), "ltr");
          await noOverflow(locale + " " + mode + " collapsed guide");
          const postsBeforeGuide = answerPosts;
          await guide.locator("summary").click();
          assert.equal(await guide.evaluate(el => el.open), true, "Rule opens before answering");
          assert.equal(await guide.locator("p").innerText(), objective.rule[locale]);
          assert.equal(await play.locator(".lesson-feedback").isVisible(), false);
          assert.equal((await play.locator(".lesson-feedback").textContent()).trim(), "");
          assert.equal(await play.locator(".lesson-correct-answer").count(), 0);
          assert.equal((await play.innerText()).includes(sentence), false, "Completed answer is not revealed by the guide");
          assert.equal((await play.innerText()).includes(card.translations[locale]), false, "Completed translation remains private");
          assert.equal(answerPosts, postsBeforeGuide, "Opening the rule does not submit an answer");
          await noOverflow(locale + " " + mode + " expanded guide");
          await screenshot(locale + "-" + mode + "-guide-320");

          // Cover both correct feedback and corrective feedback in each locale.
          const shouldBeCorrect = mode === "choice";
          state = await submit(question, shouldBeCorrect ? card.correct : card.wrong[0]);
          const result = state.feedback || state.lastReceipt?.feedback;
          assert.ok(result, "Real grading returns feedback");
          assert.equal(result.correct, shouldBeCorrect);
          assert.equal(result.clozeGreek, sentence);
          assert.equal(result.clozeTranslation, card.translations[locale]);
          assert.equal(result.clozeTranslationLang, locale);
          assert.ok(result.grammarTip, "Both correct and incorrect answers receive a teaching explanation");
          if (card.tips) assert.equal(result.grammarTip, card.tips[locale]);
          else assert.ok(result.grammarTip.startsWith(objective.rule[locale]), "Explanation uses the requested locale rule");
          const panel = play.locator(".lesson-feedback");
          await localizedText(panel, sentence, "el", "Completed Greek sentence");
          await localizedText(panel, card.translations[locale], locale, "Sentence meaning");
          await localizedText(panel, result.explanation || result.grammarTip, locale, "Grammar explanation");
          assert.equal(await play.locator(".lesson-answer-form").isVisible(), false);
          await noOverflow(locale + " " + mode + " feedback");
          await screenshot(locale + "-" + mode + "-feedback-320");
          checked.push({locale, chapter, id: question.id, mode, correct: result.correct});
          modes.add(mode);
        } else {
          const value = card ? card.correct : question.typedAnswer ? "δοκιμή"
            : await play.locator('.lesson-answer-form input[type="radio"]').first().inputValue();
          state = await submit(question, value);
        }
        state = await advance(state);
        if (!state.lesson && modes.size < 2) {
          if (!state.remaining) break;
          state = await start(play.locator(".lesson-summary-actions .primary").first());
        }
      }
      assert.deepEqual([...modes].sort(), ["choice", "typed"], locale + ": finite pool covers both controls");
      if (state.lesson) await play.locator(".lesson-play-top button").click();
      else await play.locator(".lesson-summary-actions .secondary").last().click();
      await readyHome();
    }
    assert.deepEqual(errors, [], "No uncaught frontend exceptions");
    assert.equal(checked.length, 12);
    if (artifactDir) fs.writeFileSync(path.join(artifactDir, "curriculum-ui-results.json"), JSON.stringify(checked, null, 2) + "\n");
    console.log("PASS curriculum UI: six localized live runs; choice + typed grading; expandable rule without answer leakage; localized full sentence and explanation; Greek LTR / Arabic RTL; 320px layout.");
  } catch (error) {
    await screenshot("failure-320").catch(() => {});
    console.error("Frontend errors:", errors);
    throw error;
  } finally {
    await context.close();
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
