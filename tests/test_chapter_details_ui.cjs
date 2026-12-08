"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const {chromium} = require("playwright");
const base = process.env.LEXI_BASE_URL || "http://localhost:18560";
assert.ok(["localhost", "127.0.0.1"].includes(new URL(base).hostname), "synthetic local server only");

(async () => {
  const browser = await chromium.launch({headless:true, ...(process.env.LEXI_BROWSER_CHANNEL ? {channel:process.env.LEXI_BROWSER_CHANNEL} : {})});
  try {
    const context = await browser.newContext({viewport:{width:320,height:900}});
    const page = await context.newPage(), errors = [];
    page.on("pageerror", error => errors.push(error.message));
    await page.goto(base + "/greek/");
    await page.locator("#auth-gate").waitFor({state:"visible"});
    await page.locator("#auth-lang").selectOption("en");
    await page.locator("#auth-name").fill("Chapter UI " + Date.now().toString(36));
    await page.locator("#auth-submit").click();
    await page.locator("#auth-enter").click();
    const picker = page.locator("#board-map .chapter-picker");
    await picker.waitFor();
    const read = () => page.evaluate(() => fetch("/greek/api/board?lang=" + document.documentElement.lang).then(response => response.json()));
    const initial = await read();
    assert.doesNotMatch(await page.locator("#board-map").innerText(),/family_undefined|undefined/,"legacy chapter rows keep their locked label");
    assert.equal(initial.chapters.length, 20, "all textbook chapters are named");
    for (const chapter of initial.chapters) {
      for (const lang of ["ru","en","zh","ar","es","pt"]) {
        assert.ok(chapter.names?.[lang]?.trim(), `chapter ${chapter.id}: missing ${lang} name`);
        assert.ok(chapter.topics?.[lang]?.trim(), `chapter ${chapter.id}: missing ${lang} learning topics`);
      }
    }
    const ready = () => page.waitForFunction(() => document.querySelector('#board-map .chapter-picker button[type="submit"]')?.disabled === false);
    async function apply(value) {
      await ready();
      await picker.locator('input[type="text"]').fill(value);
      const saved = page.waitForResponse(response => response.url().endsWith("/api/board") && response.request().method() === "POST" && response.request().postDataJSON()?.action === "scope");
      await picker.locator('button[type="submit"]').click();
      assert.equal((await saved).status(), 200);
      await ready();
      return read();
    }
    for (const width of [320,1280]) {
      await page.setViewportSize({width,height:900});
      for (const lang of ["ru","en","zh","ar","es","pt"]) {
        await ready(); await page.locator("#lang").selectOption(lang);
        await page.waitForFunction(value => document.documentElement.lang === value, lang);
        await ready();
        const rendered = await picker.locator(".chapter-option").evaluateAll(items => items.map(item => {
          const rect = item.getBoundingClientRect(), style = getComputedStyle(item);
          const topic = item.querySelector(".chapter-option-topics");
          return {
            id:Number(item.dataset.chapter), title:item.querySelector(".chapter-option-title")?.textContent,
            original:item.querySelector(".chapter-option-original")?.textContent,
            topics:topic?.textContent,
            label:item.querySelector("input").getAttribute("aria-labelledby"),
            description:item.querySelector("input").getAttribute("aria-describedby"),
            contentBottom:rect.bottom - parseFloat(style.paddingBottom) - parseFloat(style.borderBottomWidth),
            topicsBottom:topic?.getBoundingClientRect().bottom
          };
        }));
        assert.equal(rendered.length, 20);
        for (const item of rendered) {
          const chapter = initial.chapters.find(value => value.id === item.id);
          assert.equal(item.title, item.id + ". " + chapter.names[lang]);
          assert.equal(item.original, chapter.title, "Greek book title is available beside the localized name");
          assert.equal(item.topics, chapter.topics[lang]);
          assert.ok(item.label && item.description, "checkbox announces both title and study topics");
          assert.ok(item.topicsBottom <= item.contentBottom + 1, `${lang} ${width} chapter ${item.id}: topics overflow the card by ${item.topicsBottom - item.contentBottom}px`);
        }
        assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), `${lang} ${width}: horizontal overflow`);
        const bounds = await picker.locator(".chapter-options").evaluate(element => ({height:element.clientHeight,scroll:element.scrollHeight}));
        assert.ok(bounds.scroll > bounds.height, "long chapter list stays within its scrollable selector");
        if (width === 320 && ["ru","ar"].includes(lang) && process.env.LEXI_ARTIFACT_DIR) {
          fs.mkdirSync(process.env.LEXI_ARTIFACT_DIR,{recursive:true});
          await page.screenshot({path:process.env.LEXI_ARTIFACT_DIR + "/chapter-details-" + lang + ".png",fullPage:true});
        }
      }
    }
    await page.setViewportSize({width:320,height:900});
    await page.locator("#lang").selectOption("ru");
    await page.waitForFunction(() => document.documentElement.lang === "ru"); await ready();
    const checkbox = picker.locator('input[type="checkbox"][value="9"]');
    await checkbox.scrollIntoViewIfNeeded(); await checkbox.focus();
    const checked = await checkbox.isChecked(); await page.keyboard.press("Space");
    assert.equal(await checkbox.isChecked(), !checked, "named cards keep native keyboard selection");
    const scoped = await apply("2–10");
    assert.deepEqual(scoped.selectedChapters,[2,3,4,5,6,7,8,9,10]);
    assert.equal(scoped.nodesScope,"upcoming_lessons");
    assert.ok(new Set(scoped.nodes.map(item => item.chapter)).size >= 5, "visible route covers different selected topics");
    assert.ok(scoped.nodes.every(item => item.chapter >= 2 && item.chapter <= 10));
    assert.deepEqual(await page.locator("#board-map .lesson-list-item").evaluateAll(items => items.map(item => Number(item.dataset.chapter))), scoped.nodes.map(item => item.chapter));
    assert.equal(await page.locator("#board-map .lesson-rotation-note").count(),1);
    assert.ok((await page.locator("#board-map .lesson-resume").textContent()).includes(initial.chapters.find(item => item.id === scoped.round).names.ru));
    await page.locator("#board-map .lesson-resume button").click();
    await page.locator(".lesson-answer-form").waitFor();
    const active = await read();
    assert.ok((await page.locator(".lesson-play-context").innerText()).includes(initial.chapters.find(item => item.id === active.lesson.chapter).names.ru));
    assert.equal(await page.locator(".lesson-learning-goal").innerText(),active.lesson.goal);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth + 1), "named lesson context fits mobile");
    await page.locator(".lesson-play-top button").click(); await ready();
    const parked = await apply("3");
    assert.equal(parked.nodesScope,"chapter");
    assert.doesNotMatch(await page.locator("#board-map").innerText(),/family_undefined|undefined/,"single-chapter locked rows have translated labels");
    assert.equal(await page.locator("#board-map .lesson-rotation-note").count(),0,"single chapter retains its own eight lessons");
    const restored = await apply("2–10");
    assert.equal(restored.lesson.runId,active.lesson.runId,"changing named chapter scope preserves the saved run");
    assert.deepEqual(errors,[]);
    console.log("PASS chapter names/topics and card containment in all six locales at 320/1280px; keyboard selection; varied route labels; named active lesson and parked-run continuity");
  } finally { await browser.close(); }
})().catch(error => {console.error(error);process.exitCode=1;});
