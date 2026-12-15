chrome.storage.local.get(['mt_token', 'mt_api_base'], (res) => {
  if (res.mt_token) document.getElementById('tok').value = res.mt_token;
  if (res.mt_api_base) document.getElementById('api').value = res.mt_api_base;
});

document.getElementById('save').addEventListener('click', () => {
  const val = document.getElementById('tok').value.trim();
  const api = document.getElementById('api').value.trim();
  chrome.storage.local.set({ mt_token: val, mt_api_base: api }, () => {
    document.getElementById('st').innerText = '✅ Сохранено!';
  });
});
