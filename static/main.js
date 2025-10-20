// main.js
async function fetchFiles() {
  const res = await fetch('/api/files');
  const files = await res.json();
  const container = document.getElementById('filesList');
  if (files.length === 0) {
    container.innerHTML = '<p>Nenhum arquivo disponível.</p>';
    return;
  }
  container.innerHTML = '';
  files.forEach(f => {
    const div = document.createElement('div');
    div.className = 'file-card';
    div.innerHTML = `
      <strong>${f.filename}</strong>
      <div class="muted">Tamanho: ${formatBytes(f.size)} • Downloads: ${f.downloads || 0}</div>
      <div><a href="${f.download_url}" target="_blank" rel="noopener">Baixar</a></div>
    `;
    container.appendChild(div);
  });
}

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  const sizes = ['B','KB','MB','GB','TB'];
  const i = Math.floor(Math.log(bytes) / Math.log(1024));
  return parseFloat((bytes / Math.pow(1024, i)).toFixed(2)) + ' ' + sizes[i];
}

document.getElementById('uploadForm').addEventListener('submit', async (ev) => {
  ev.preventDefault();
  const feedback = document.getElementById('feedback');
  const fileInput = document.getElementById('fileInput');
  if (!fileInput.files.length) return;
  const file = fileInput.files[0];
  const formData = new FormData();
  formData.append('file', file);
  feedback.textContent = 'Enviando...';
  try {
    const res = await fetch('/api/upload', {
      method: 'POST',
      body: formData
    });
    if (!res.ok) {
      const err = await res.json().catch(()=>null);
      feedback.textContent = err?.error || 'Erro no upload';
    } else {
      const data = await res.json();
      feedback.innerHTML = `Upload OK. <a href="${data.download_url}" target="_blank">Abrir link</a>`;
      fileInput.value = '';
      fetchFiles();
    }
  } catch (e) {
    feedback.textContent = 'Erro de conexão';
  }
});

fetchFiles();
setInterval(fetchFiles, 10000);
