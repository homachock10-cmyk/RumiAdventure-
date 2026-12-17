#!/usr/bin/env node
'use strict';

const fs = require('fs');
const vm = require('vm');
const assert = require('assert');
const path = process.argv[2] || 'index.html';
const html = fs.readFileSync(path, 'utf8');
const scriptMatch = html.match(/<script[^>]*>([\\s\\S]*?)<\\/script>/i);
assert(scriptMatch, 'Inline game script is missing');
let script = scriptMatch[1];

// Expose private game state only inside this disposable test VM.
const probe = 'window.__audit={get level(){return level},get levelNames(){return levelNames},get enemies(){return enemies},get player(){return p},get keys(){return keys},get over(){return over},get won(){return won},get changingLevel(){return changingLevel},get canvas(){return c},attack,reset,finish,jump,hitPlayer,update};';
const close = script.lastIndexOf('})();');
assert(close >= 0, 'Game IIFE closing marker is missing');
script = script.slice(0, close) + probe + script.slice(close);

const elements = new Map();
function element(id) {
  if (!elements.has(id)) {
    elements.set(id, {
      id, style: {}, textContent: '', width: 0, height: 0, handlers: {},
      addEventListener(type, fn) { (this.handlers[type] ||= []).push(fn); },
      setPointerCapture() {},
    });
  }
  return elements.get(id);
}
const canvasContext = { setTransform() {}, imageSmoothingEnabled: true };
element('game').getContext = () => canvasContext;
const document = { getElementById: element, querySelector: () => element('enemyLabel') };
const timers = [];
const sandbox = {
  document, window: null, innerWidth: 960, innerHeight: 540, devicePixelRatio: 2,
  addEventListener() {}, requestAnimationFrame() { return 1; },
  setTimeout(fn) { timers.push(fn); return timers.length; }, clearTimeout() {},
  console, Math,
};
sandbox.window = sandbox;
vm.runInNewContext(script, sandbox, { filename: path, timeout: 3000 });
const game = sandbox.__audit;
assert(game, 'Game test probe was not initialized');

assert.strictEqual(game.levelNames.length, 5, 'There must be exactly five acts');
assert.deepStrictEqual(Array.from(game.levelNames), [
  'ЛЕС ТЕНЕЙ', 'ПРОКЛЯТЫЕ РУИНЫ', 'ОГНЕННАЯ ПЕЩЕРА',
  'ЗАМОК ПОВЕЛИТЕЛЯ ТЬМЫ', 'ЗАРАЖЁННЫЕ ЗЕМЛИ',
]);
assert.strictEqual(game.level, 0);
assert.strictEqual(game.enemies.length, 8, 'Act 1 enemy count mismatch');
assert.strictEqual(game.canvas.width, 768, 'Canvas internal width must use 40% of DPR-scaled width');
assert.strictEqual(game.canvas.height, 432, 'Canvas internal height must use 40% of DPR-scaled height');
assert(html.includes('#hud,#controls,#hint{visibility:hidden}'), 'HUD and controls must be hidden behind the start menu');
assert(element('startGame').handlers.click?.length, 'Start button click handler is missing');
element('startGame').handlers.click[0]();
assert.strictEqual(element('intro').style.display, 'none', 'Start button did not close the intro');
assert.strictEqual(element('hud').style.visibility, 'visible', 'HUD did not appear after starting');
assert.strictEqual(element('controls').style.visibility, 'visible', 'Touch controls did not appear after starting');
assert.strictEqual(element('hint').style.visibility, 'visible', 'Control hint did not appear after starting');

// Pointer controls must be wired and release movement when the pointer is lifted.
assert(element('left').handlers.pointerdown?.length, 'Left control pointerdown is missing');
assert(element('left').handlers.pointerup?.length, 'Left control pointerup is missing');
element('left').handlers.pointerdown[0]({ preventDefault() {}, pointerId: 1 });
assert.strictEqual(game.keys.left, true, 'Left control did not start movement');
element('left').handlers.pointerup[0]({});
assert.strictEqual(game.keys.left, false, 'Left control did not stop movement');
assert(element('jump').handlers.pointerdown?.length, 'Jump control is not wired');
assert(element('attack').handlers.pointerdown?.length, 'Attack control is not wired');

// Verify damage and invulnerability frames.
const hpBefore = game.player.hp;
game.hitPlayer(10);
assert.strictEqual(game.player.hp, hpBefore - 10, 'Player damage was not applied');
game.hitPlayer(10);
assert.strictEqual(game.player.hp, hpBefore - 10, 'Invulnerability frames did not prevent repeated damage');

// Complete each act and execute the actual transition timer callback.
const expectedCounts = [10, 12, 9, 12]; // Act V includes 11 enemies plus the boss.
for (let nextAct = 1; nextAct <= 4; nextAct++) {
  game.update(0.5); // Let the previous attack cooldown expire, as in the real frame loop.
  game.enemies.forEach(enemy => { enemy.alive = false; });
  game.attack();
  assert.strictEqual(game.changingLevel, true, `Act ${nextAct} transition did not lock attacks`);
  const before = game.level;
  game.attack();
  assert.strictEqual(game.level, before, 'A repeated attack skipped an act during the transition');
  assert(timers.length, 'Act transition timer was not scheduled');
  timers.shift()();
  assert.strictEqual(game.level, nextAct, `Expected to enter act ${nextAct + 1}`);
  assert.strictEqual(game.changingLevel, false, 'Transition lock was not released');
  assert.strictEqual(game.enemies.length, expectedCounts[nextAct - 1], `Act ${nextAct + 1} enemy count mismatch`);
}
assert(game.enemies.some(enemy => enemy.type === 'boss'), 'Final boss is missing from Act V');
assert.strictEqual(game.enemies.filter(enemy => enemy.alive).length, 12, 'Final act should contain 11 enemies and one boss');

game.update(0.5);
game.enemies.forEach(enemy => { enemy.alive = false; });
game.attack();
assert.strictEqual(game.over, true, 'Final act did not end the game');
assert.strictEqual(game.won, true, 'Final act did not produce a victory');

// Restart must restore a clean first-act state.
game.reset();
assert.strictEqual(game.level, 0);
assert.strictEqual(game.player.hp, 100);
assert.strictEqual(game.over, false);
assert.strictEqual(game.enemies.length, 8);
game.finish(false);
assert.strictEqual(game.over, true);
assert.strictEqual(game.won, false);

console.log('PASS: five-act progression, final boss, win/loss, restart, damage cooldown, mobile controls, menu visibility, and 40% canvas renderer.');
