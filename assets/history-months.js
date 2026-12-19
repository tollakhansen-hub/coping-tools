// Leave all entries visible without JavaScript, including for printing.
(() => {
  const months = document.querySelectorAll('details.history-month');
  const monthFor = hash => document.getElementById(hash.slice(1))?.closest('details.history-month');
  const initial = monthFor(location.hash);
  months.forEach(month => { month.open = month === initial; });

  function reveal(hash) {
    const month = monthFor(hash);
    if (month) month.open = true;
  }

  document.querySelectorAll('main a[href^="#"]').forEach(link => {
    link.addEventListener('click', () => reveal(link.hash));
  });
  window.addEventListener('hashchange', () => reveal(location.hash));

  let closed;
  window.addEventListener('beforeprint', () => {
    closed = Array.from(months).filter(month => !month.open);
    closed.forEach(month => { month.open = true; });
  });
  window.addEventListener('afterprint', () => {
    closed?.forEach(month => { month.open = false; });
  });
})();
