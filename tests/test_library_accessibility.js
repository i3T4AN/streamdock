// i3T4AN (Ethan Blair)
// Project: streamdock
// File: tests/test_library_accessibility.js
// First tracked: 2026-12-31

// Offline accessibility regression checks. Run: node tests/test_library_accessibility.js
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const root = path.resolve(__dirname, '..', 'frontend');
const page = fs.readFileSync(path.join(root, 'index.html'), 'utf8');
assert.match(page, /<input[^>]+id="librarySearch"[^>]+aria-label="Search library"/);
assert.match(page, /<div[^>]+id="playerModal"[^>]+role="dialog"[^>]+aria-labelledby="playerTitle"/);
assert.match(page, /<div[^>]+id="playerTitle">Now Playing<\/div>/);
assert.match(page, /<button[^>]+id="playerClose"[^>]+aria-label="Close media player"/);

// Render a fictional media detail directly with fake elements. No fetch, playback,
// network requests or actual media is involved.
const modal = {innerHTML: ''};
const video = {addEventListener() {}, play() { return Promise.resolve(); }};
const context = vm.createContext({
    document: {
        addEventListener() {},
        getElementById(id) { return id === 'videoPlayer' ? video : null; }
    }
});
vm.runInContext(fs.readFileSync(path.join(root, 'js', 'player.js'), 'utf8'), context);
const player = vm.runInContext('Player', context);
player.modal = modal;
player.loadProgress = () => {};
player.startProgressInterval = () => {};
player.renderDetailView({id: 1, title: 'Example local media', media_type: 'movie'});
assert.match(modal.innerHTML, /<h1[^>]+id="playerTitle">Example local media<\/h1>/);
assert.match(modal.innerHTML, /<button[^>]+id="detailBackBtn"[^>]+aria-label="Back to library"/);
console.log('Library accessibility checks passed');
