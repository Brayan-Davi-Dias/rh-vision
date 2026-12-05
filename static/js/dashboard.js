// Painel RH Vision
function brl(v) { return 'R$ ' + Number(v || 0).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2}); }
document.addEventListener('DOMContentLoaded', async () => {
  const res = await fetch('/api/dashboard/resumo');
  if (!res.ok) return;
  const data = await res.json();
  const m = data.metricas;
  document.getElementById('metricas').innerHTML =
    '<div class="metrica"><b>' + m.total_funcionarios + '</b>Funcionários ativos</div>' +
    '<div class="metrica"><b>' + m.total_departamentos + '</b>Departamentos</div>' +
    '<div class="metrica"><b>' + m.vagas_abertas + '</b>Vagas abertas</div>' +
    '<div class="metrica"><b>' + m.total_candidatos + '</b>Candidatos</div>' +
    '<div class="metrica"><b>' + m.ponto_hoje + '</b>Registros de ponto hoje</div>' +
    '<div class="metrica"><b>' + m.ferias_pendentes + '</b>Férias pendentes</div>' +
    '<div class="metrica"><b>' + brl(m.folha_bruta) + '</b>Folha bruta / mês</div>' +
    '<div class="metrica"><b>' + brl(m.custo_folha) + '</b>Custo total estimado</div>';
  document.getElementById('por-departamento').innerHTML =
    '<table><tr><th>Departamento</th><th>Funcionários</th></tr>' +
    data.por_departamento.map(d => '<tr><td>' + d.nome + '</td><td>' + d.total + '</td></tr>').join('') + '</table>';
  document.getElementById('ferias-pendentes').innerHTML = data.ferias_pendentes.length
    ? '<table><tr><th>Funcionário</th><th>Início</th><th>Fim</th><th>Dias</th></tr>' +
      data.ferias_pendentes.map(f => '<tr><td>' + f.funcionario + '</td><td>' + f.data_inicio + '</td><td>' + f.data_fim + '</td><td>' + f.dias + '</td></tr>').join('') + '</table>'
    : '<p>Nenhuma solicitação pendente.</p>';
  document.getElementById('vagas-abertas').innerHTML = data.vagas_abertas.length
    ? '<table><tr><th>Vaga</th><th>Departamento</th><th>Candidatos</th></tr>' +
      data.vagas_abertas.map(v => '<tr><td>' + v.titulo + '</td><td>' + (v.departamento || '—') + '</td><td>' + v.total_candidatos + '</td></tr>').join('') + '</table>'
    : '<p>Nenhuma vaga aberta.</p>';
});
