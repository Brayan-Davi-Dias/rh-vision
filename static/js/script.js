// Login RH Vision
document.addEventListener('DOMContentLoaded', () => {
  const form = document.getElementById('login-form');
  if (!form) return;
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const id = document.getElementById('login-id').value.trim();
    const senha = document.getElementById('login-senha').value;
    const erro = document.getElementById('login-erro');
    const res = await fetch('/api/login', {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({id, senha})});
    const data = await res.json();
    if (data.sucesso) { window.location.href = data.redirect || '/dashboard'; }
    else if (erro) { erro.textContent = data.mensagem || 'Credenciais inválidas.'; }
  });
});
