/* Optional maintainer language navigation; same opt-in key as the public site. */
(() => {
  const key = 'coping-tools-footer-language-switch';
  const url = new URL(location.href);
  const setting = url.searchParams.get('language-switch');
  const explicitChoice = setting === '1' || setting === '0';
  let enabled = setting === '1';
  try {
    if (explicitChoice) {
      if (enabled) localStorage.setItem(key, '1');
      else localStorage.removeItem(key);
    } else {
      enabled = localStorage.getItem(key) === '1';
    }
  } catch {
    // Explicit opt-in can still work for this page if browser storage is blocked.
  }
  if (explicitChoice) {
    url.searchParams.delete('language-switch');
    try { history.replaceState(null, '', url); } catch {}
  }
  if (!enabled) return;
  const footer = document.querySelector('footer .footer-links') ||
    document.querySelector('footer .copyright');
  const current = document.documentElement.lang;
  const other = current === 'es' ? 'en' : 'es';
  const alternate = document.querySelector('link[rel="alternate"][hreflang="' + other + '"]');
  if (!footer || !alternate) return;
  const switcher = document.createElement('span');
  switcher.dataset.footerLanguageSwitch = '';
  switcher.setAttribute('role', 'group');
  switcher.setAttribute('aria-label', current === 'es' ? 'Idioma' : 'Page language');
  for (const [language, label] of [['en', 'English'], ['es', 'Español']]) {
    const option = document.createElement(language === current ? 'abbr' : 'a');
    option.textContent = language.toUpperCase();
    option.lang = language;
    if (language === current) {
      option.title = label;
      option.setAttribute('aria-current', 'page');
    } else {
      const target = new URL(new URL(alternate.href).pathname, location.origin);
      target.searchParams.set('lang', language);
      // Preserve an explicit single-page opt-in when storage is unavailable.
      target.searchParams.set('language-switch', '1');
      option.href = target.pathname + target.search;
      option.hreflang = language;
      option.setAttribute('aria-label', label);
    }
    if (language === 'es') switcher.append(' / ');
    switcher.append(option);
  }
  footer.append(switcher);
  const homeSwitch = document.querySelector('.preview-footer-language');
  if (homeSwitch) homeSwitch.hidden = true;
})();
