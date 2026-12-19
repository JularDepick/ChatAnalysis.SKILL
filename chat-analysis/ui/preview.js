(function () {
  'use strict';
  var root = document.documentElement;
  var body = document.body;
  var themeLink = document.getElementById('themeStylesheet');
  var layoutLink = document.getElementById('layoutStylesheet');
  var themeToggle = document.getElementById('themeToggle');
  var previewState = document.getElementById('previewState');
  var themeButtons = document.querySelectorAll('[data-theme-option]');
  var layoutButtons = document.querySelectorAll('[data-layout-option]');
  var themeNames = { apple: 'Apple', nord: 'Nord', dracula: 'Dracula', gruvbox: 'Gruvbox', solarized: 'Solarized' };
  var layoutNames = { standard: 'Standard', wide: 'Wide', magazine: 'Magazine', compact: 'Compact' };
  var state = { theme: 'apple', layout: 'standard' };

  function currentTheme() { return root.getAttribute('data-theme') === 'dark' ? 'dark' : 'light'; }

  function update() {
    var dark = currentTheme() === 'dark';
    themeLink.setAttribute('href', 'themes/' + state.theme + '.css');
    layoutLink.setAttribute('href', 'layouts/' + state.layout + '.css');
    body.setAttribute('data-layout', state.layout);
    for (var i = 0; i < themeButtons.length; i++) {
      themeButtons[i].setAttribute('aria-pressed', themeButtons[i].getAttribute('data-theme-option') === state.theme ? 'true' : 'false');
    }
    for (var j = 0; j < layoutButtons.length; j++) {
      layoutButtons[j].setAttribute('aria-pressed', layoutButtons[j].getAttribute('data-layout-option') === state.layout ? 'true' : 'false');
    }
    themeToggle.textContent = dark ? '浅色' : '暗色';
    themeToggle.setAttribute('aria-label', dark ? '切换为浅色主题' : '切换为暗色主题');
    previewState.textContent = themeNames[state.theme] + ' · ' + layoutNames[state.layout] + ' · ' + (dark ? '暗色' : '浅色');
  }

  themeToggle.addEventListener('click', function () {
    root.setAttribute('data-theme', currentTheme() === 'dark' ? 'light' : 'dark');
    update();
  });
  for (var i = 0; i < themeButtons.length; i++) {
    themeButtons[i].addEventListener('click', function () {
      state.theme = this.getAttribute('data-theme-option');
      update();
    });
  }
  for (var j = 0; j < layoutButtons.length; j++) {
    layoutButtons[j].addEventListener('click', function () {
      state.layout = this.getAttribute('data-layout-option');
      update();
    });
  }
  update();
})();
