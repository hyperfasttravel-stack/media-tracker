chrome.storage.local.get(['mt_token'], (res) => {
  if (res.mt_token) document.getElementById('tok').value = res.mt_token;
});

document.getElementById('save').addEventListener('click', () => {
  const val = document.getElementById('tok').value.trim();
  chrome.storage.local.set({ mt_token: val }, () => {
    document.getElementById('st').innerText = '✅ Токен сохранён!';
  });
});
