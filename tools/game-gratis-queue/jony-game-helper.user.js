// ==UserScript==
// @name         Jony Game Helper — Antrean Game Gratis
// @namespace    jony.game.helper
// @version      1.0.0
// @description  Panel bantu di dalam game: checklist quest/klaim, timer cooldown, target material. Klik tetap manual oleh pemain/sesi resmi — tanpa auto-play, tanpa auto-klik, tanpa menghindari captcha.
// @match        https://play.pixels.xyz/*
// @match        https://subterra.run/*
// @match        https://www.godsunchained.com/*
// @match        https://godsunchained.com/*
// @match        https://openloot.com/*
// @match        https://parallel.life/*
// @grant        none
// ==/UserScript==

(function () {
  'use strict';

  var HOST = location.hostname;
  var PLANS = {
    'play.pixels.xyz': {
      title: 'Pixels — xvvif',
      items: [
        'Cek kredit Daily Login 300 Coins',
        "Quest 'Shoulda Wood-a': kumpulkan 3 Logs (50 Coins)",
        "Quest 'Welcome Back, Partner!'",
        "Quest 'Welcome to Buck's Galore'",
        'Klaim Stacked Tasks / mailbox / Offers',
        'Target: Reputation 5 -> 2.000 untuk withdraw PIXEL'
      ]
    },
    'subterra.run': {
      title: 'Subterra — celbab1111',
      items: [
        'Klaim faucet (5-10 SUBT), cooldown ±10 menit',
        'Digging: pakai semua hit (Tin/Coal/Copper)',
        'Bonus harian + quest yang bisa diklaim',
        'Mini-game gratis berhadiah',
        'Iklan gratis: tonton selesai, tutup benar, tanpa CTA',
        'Target Tin Miner: Tin 2/10, Coal 2/8, Copper 1/6',
        'Jaga energi miner (kunjungan < 48 jam)'
      ]
    },
    'godsunchained.com': {
      title: 'Gods Unchained — InjuredDoomcaller',
      items: ['Cek klaim/event gratis web', '140 kartu, GODS 0', 'Gameplay di launcher perangkat']
    },
    'www.godsunchained.com': {
      title: 'Gods Unchained — InjuredDoomcaller',
      items: ['Cek klaim/event gratis web', '140 kartu, GODS 0', 'Gameplay di launcher perangkat']
    },
    'openloot.com': {
      title: 'Big Time / Open Loot — celbab1111',
      items: ['Login Google', 'Cek saldo $BIGTIME / Gold Ticket', 'Klaim/event gratis', 'Jangan unggah ID']
    },
    'parallel.life': {
      title: 'Parallel TCG — CELBAB1111',
      items: ['Cek GLINTS / rank / achievements', 'Klaim/event gratis', 'Jangan hubungkan wallet']
    }
  };

  var plan = PLANS[HOST];
  if (!plan) return;

  var KEY = 'jony-helper-' + HOST;
  var done = {};
  try { done = JSON.parse(localStorage.getItem(KEY) || '{}'); } catch (e) { done = {}; }

  var box = document.createElement('div');
  box.style.cssText = 'position:fixed;right:12px;bottom:12px;z-index:2147483647;' +
    'background:rgba(12,14,20,.94);color:#f2f4f8;font:13px/1.45 system-ui,sans-serif;' +
    'border:1px solid #3a4152;border-radius:12px;padding:12px 14px;max-width:300px;' +
    'box-shadow:0 8px 28px rgba(0,0,0,.45)';

  var html = '<div style="font-weight:700;margin-bottom:8px">' + plan.title + '</div>';
  plan.items.forEach(function (item, i) {
    var checked = done[i] ? ' checked' : '';
    var style = done[i] ? 'text-decoration:line-through;opacity:.55' : '';
    html += '<label style="display:block;margin:4px 0;cursor:pointer;' + style + '">' +
      '<input type="checkbox" data-i="' + i + '"' + checked + '> ' + item + '</label>';
  });
  html += '<div style="margin-top:8px;opacity:.7;font-size:11px">' +
    'Timer faucet Subterra: <span id="jony-timer">klik Mulai</span> ' +
    '<button id="jony-start" style="margin-left:6px">Mulai 10:00</button></div>';
  box.innerHTML = html;
  document.body.appendChild(box);

  box.addEventListener('change', function (ev) {
    var i = ev.target.getAttribute('data-i');
    if (i === null) return;
    done[i] = ev.target.checked;
    localStorage.setItem(KEY, JSON.stringify(done));
    ev.target.parentNode.style.textDecoration = ev.target.checked ? 'line-through' : '';
    ev.target.parentNode.style.opacity = ev.target.checked ? '.55' : '';
  });

  var btn = document.getElementById('jony-start');
  var label = document.getElementById('jony-timer');
  var timer = null;
  btn.addEventListener('click', function () {
    var left = 600;
    clearInterval(timer);
    timer = setInterval(function () {
      left -= 1;
      if (left <= 0) {
        clearInterval(timer);
        label.textContent = 'SIAP KLAIM';
        return;
      }
      var m = Math.floor(left / 60), s = left % 60;
      label.textContent = m + ':' + (s < 10 ? '0' : '') + s;
    }, 1000);
  });
})();
