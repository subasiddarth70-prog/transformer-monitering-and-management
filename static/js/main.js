// Real-time Clock and Status Updates
function updateLiveClock() {
  const now = new Date();
  const dateStr = now.toLocaleDateString('en-US', { weekday: 'short', year: 'numeric', month: 'short', day: 'numeric' });
  const timeStr = now.toLocaleTimeString('en-US', { hour12: true, hour: '2-digit', minute: '2-digit', second: '2-digit' });
  
  const clockElem = document.getElementById('scada-clock');
  const dateElem = document.getElementById('scada-date');
  if (clockElem) clockElem.innerText = timeStr;
  if (dateElem) dateElem.innerText = dateStr;
}

// Dark / Light Theme Toggle
function toggleTheme() {
  document.body.classList.toggle('light-mode');
  const isLight = document.body.classList.contains('light-mode');
  localStorage.setItem('scada_theme', isLight ? 'light' : 'dark');
  const themeBtn = document.getElementById('theme-toggle-btn');
  if (themeBtn) {
    themeBtn.innerHTML = isLight ? '<i class="fas fa-moon"></i>' : '<i class="fas fa-sun"></i>';
  }
}

// Load persisted theme
document.addEventListener('DOMContentLoaded', () => {
  const savedTheme = localStorage.getItem('scada_theme');
  if (savedTheme === 'light') {
    document.body.classList.add('light-mode');
  }
  setInterval(updateLiveClock, 1000);
  updateLiveClock();
});
