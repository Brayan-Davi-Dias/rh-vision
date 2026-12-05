// Demo estática RH Vision — dados fictícios, sem backend.
const funcionarios = [
  {nome: 'Camila Ferreira', cargo: 'Desenvolvedora Front-end', dep: 'Tecnologia', admissao: '2023-02-06', salario: 5200, status: 'ativo'},
  {nome: 'Ricardo Souza', cargo: 'Gerente de Projetos', dep: 'Tecnologia', admissao: '2021-05-10', salario: 8500, status: 'ativo'},
  {nome: 'Patrícia Almeida', cargo: 'Analista de RH', dep: 'Recursos Humanos', admissao: '2020-08-17', salario: 6200, status: 'ativo'},
  {nome: 'Marcos Lima', cargo: 'Analista Financeiro', dep: 'Financeiro', admissao: '2022-01-12', salario: 4800, status: 'ativo'},
  {nome: 'Juliana Rocha', cargo: 'Designer UI/UX', dep: 'Marketing', admissao: '2022-09-05', salario: 5000, status: 'ativo'},
  {nome: 'Fernando Alves', cargo: 'Auxiliar Administrativo', dep: 'Operações', admissao: '2021-11-22', salario: 2800, status: 'ativo'},
  {nome: 'Beatriz Santos', cargo: 'Desenvolvedora Back-end', dep: 'Tecnologia', admissao: '2024-03-04', salario: 5800, status: 'ativo'},
  {nome: 'Thiago Oliveira', cargo: 'Analista de RH', dep: 'Recursos Humanos', admissao: '2024-07-15', salario: 4500, status: 'ativo'},
];
const departamentos = [
  {nome: 'Tecnologia', resp: 'Ricardo Souza', total: 3},
  {nome: 'Recursos Humanos', resp: 'Patrícia Almeida', total: 2},
  {nome: 'Financeiro', resp: 'Marcos Lima', total: 1},
  {nome: 'Marketing', resp: 'Juliana Rocha', total: 1},
  {nome: 'Operações', resp: 'Fernando Alves', total: 1},
];
const vagas = [
  {titulo: 'Desenvolvedor(a) Front-end', dep: 'Tecnologia', salario: 5200, cand: 2, status: 'aberta'},
  {titulo: 'Analista de RH', dep: 'Recursos Humanos', salario: 4500, cand: 2, status: 'aberta'},
  {titulo: 'Auxiliar Administrativo', dep: 'Operações', salario: 2800, cand: 2, status: 'aberta'},
  {titulo: 'Designer UI/UX', dep: 'Marketing', salario: 5000, cand: 0, status: 'fechada'},
];
const candidatos = [
  {nome: 'Ana Beatriz Costa', vaga: 'Desenvolvedor(a) Front-end', status: 'entrevista'},
  {nome: 'Lucas Mendes', vaga: 'Desenvolvedor(a) Front-end', status: 'em analise'},
  {nome: 'Mariana Lopes', vaga: 'Analista de RH', status: 'aprovado'},
  {nome: 'Pedro Henrique Silva', vaga: 'Analista de RH', status: 'em analise'},
  {nome: 'Larissa Gomes', vaga: 'Auxiliar Administrativo', status: 'entrevista'},
  {nome: 'Rafael Duarte', vaga: 'Auxiliar Administrativo', status: 'reprovado'},
];
const ponto = [
  {nome: 'Camila Ferreira', entrada: '08:00', almoco: '12:00', retorno: '13:00', saida: '—'},
  {nome: 'Ricardo Souza', entrada: '08:05', almoco: '12:10', retorno: '13:05', saida: '—'},
  {nome: 'Patrícia Almeida', entrada: '08:00', almoco: '—', retorno: '—', saida: '—'},
  {nome: 'Marcos Lima', entrada: '08:15', almoco: '12:00', retorno: '13:00', saida: '18:00'},
];
const ferias = [
  {nome: 'Camila Ferreira', inicio: '2027-02-15', fim: '2027-03-01', dias: 15, status: 'aprovada'},
  {nome: 'Juliana Rocha', inicio: '2026-12-21', fim: '2027-01-04', dias: 15, status: 'pendente'},
  {nome: 'Fernando Alves', inicio: '2026-12-07', fim: '2026-12-21', dias: 15, status: 'aprovada'},
];
function brl(v) { return 'R$ ' + Number(v).toLocaleString('pt-BR', {minimumFractionDigits: 2, maximumFractionDigits: 2}); }
function tabela(linhas, cols) {
  return '<div class="tabela"><table><tr>' + cols.map(c => '<th>' + c + '</th>').join('') + '</tr>' +
    linhas.map(l => '<tr>' + l.map(v => '<td>' + v + '</td>').join('') + '</tr>').join('') + '</table></div>';
}
document.querySelectorAll('[data-perfil]').forEach(b => b.addEventListener('click', () => {
  document.getElementById('tela-login').style.display = 'none';
  document.getElementById('tela-app').style.display = 'block';
  document.getElementById('menu').style.display = 'block';
  document.getElementById('boas-vindas').textContent = 'Olá, ' + b.dataset.perfil;
  const folhaBruta = funcionarios.reduce((s, f) => s + f.salario, 0);
  document.getElementById('metricas').innerHTML =
    '<div class="metrica"><b>8</b>Funcionários ativos</div>' +
    '<div class="metrica"><b>5</b>Departamentos</div>' +
    '<div class="metrica"><b>3</b>Vagas abertas</div>' +
    '<div class="metrica"><b>6</b>Candidatos</div>' +
    '<div class="metrica"><b>4</b>Registros de ponto hoje</div>' +
    '<div class="metrica"><b>1</b>Férias pendentes</div>' +
    '<div class="metrica"><b>' + brl(folhaBruta) + '</b>Folha bruta / mês</div>' +
    '<div class="metrica"><b>' + brl(folhaBruta * 1.28) + '</b>Custo total estimado</div>';
  document.getElementById('por-departamento').innerHTML = tabela(
    departamentos.map(d => [d.nome, d.total]), ['Departamento', 'Funcionários']);
  document.getElementById('vagas-abertas').innerHTML = tabela(
    vagas.filter(v => v.status === 'aberta').map(v => [v.titulo, v.dep, v.cand]),
    ['Vaga', 'Departamento', 'Candidatos']);
  document.getElementById('lista-funcionarios').innerHTML = tabela(
    funcionarios.map(f => [f.nome, f.cargo, f.dep, f.admissao, brl(f.salario), '<span class="tag">' + f.status + '</span>']),
    ['Nome', 'Cargo', 'Departamento', 'Admissão', 'Salário', 'Status']);
  document.getElementById('lista-departamentos').innerHTML = tabela(
    departamentos.map(d => [d.nome, d.resp, d.total]), ['Departamento', 'Responsável', 'Funcionários']);
  document.getElementById('lista-vagas').innerHTML = tabela(
    vagas.map(v => [v.titulo, v.dep, brl(v.salario), v.cand, '<span class="tag">' + v.status + '</span>']),
    ['Vaga', 'Departamento', 'Salário', 'Candidatos', 'Status']);
  document.getElementById('lista-candidatos').innerHTML = tabela(
    candidatos.map(c => [c.nome, c.vaga, '<span class="tag">' + c.status + '</span>']),
    ['Nome', 'Vaga', 'Status']);
  document.getElementById('lista-ponto').innerHTML = tabela(
    ponto.map(p => [p.nome, p.entrada, p.almoco, p.retorno, p.saida]),
    ['Funcionário', 'Entrada', 'Saída almoço', 'Retorno', 'Saída']);
  document.getElementById('lista-ferias').innerHTML = tabela(
    ferias.map(f => [f.nome, f.inicio, f.fim, f.dias, '<span class="tag">' + f.status + '</span>']),
    ['Funcionário', 'Início', 'Fim', 'Dias', 'Status']);
  document.getElementById('lista-folha').innerHTML = tabela(
    funcionarios.map(f => {
      const desc = Math.round(f.salario * 0.11 * 100) / 100;
      return [f.nome, f.cargo, brl(f.salario), brl(desc), brl(f.salario - desc)];
    }), ['Funcionário', 'Cargo', 'Bruto', 'Desconto (11%)', 'Líquido']);
}));
document.querySelectorAll('#menu button[data-aba]').forEach(b => b.addEventListener('click', () => {
  document.querySelectorAll('#menu button[data-aba]').forEach(x => x.classList.remove('ativo'));
  b.classList.add('ativo');
  ['painel', 'funcionarios', 'departamentos', 'vagas', 'ponto', 'folha'].forEach(a => {
    document.getElementById('aba-' + a).style.display = a === b.dataset.aba ? 'block' : 'none';
  });
}));
document.getElementById('btn-sair').addEventListener('click', () => location.reload());
