// Formulários do RH Vision — envia JSON para a API e recarrega em caso de sucesso.
async function enviarForm(idForm, url, msgId) {
  const form = document.getElementById(idForm);
  if (!form) return;
  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const dados = Object.fromEntries(new FormData(form).entries());
    if (dados.salario !== undefined && dados.salario !== '') dados.salario = parseFloat(dados.salario);
    if (dados.cargo_id) dados.cargo_id = parseInt(dados.cargo_id, 10);
    if (dados.departamento_id) dados.departamento_id = parseInt(dados.departamento_id, 10);
    if (dados.funcionario_id) dados.funcionario_id = parseInt(dados.funcionario_id, 10);
    const res = await fetch(url, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(dados)});
    const data = await res.json().catch(() => ({}));
    const msg = document.getElementById(msgId);
    if (res.ok) { window.location.reload(); }
    else if (msg) { msg.textContent = data.erro || data.mensagem || 'Não foi possível salvar. Verifique os dados.'; }
  });
}
