// Localmente: REACT_APP_API_URL=http://localhost:5000 em front_end/.env
export const API_URL = process.env.REACT_APP_API_URL || "http://localhost:5000";

// Comparações por rodada antes da tela de agradecimento.
export const N_COMPARACOES = 40;

export const TITULO = "Como pessoas e Inteligência Artificial percebem Brasília";

// "\n\n" marca um novo parágrafo na tela.
export const APRESENTACAO =
  "Esta é uma pesquisa do Departamento de Ciência da Computação da Universidade de Brasília. " +
  "O objetivo é entender como as pessoas percebem diferentes áreas do Plano Piloto, e comparar essa " +
  "percepção com a de um modelo de Inteligência Artificial.\n\n" +
  "Em cada etapa, vão aparecer duas imagens de ruas de Brasília e uma pergunta, por exemplo, " +
  "'Qual destes lugares parece mais seguro?'. Basta clicar na imagem que melhor responde à pergunta. " +
  "Se você achar os dois lugares muito parecidos, ou se não souber responder, use os botões abaixo " +
  "das fotos. Não existe resposta certa ou errada.";

export const TCLE =
  `Você está sendo convidado(a) a participar da pesquisa '${TITULO}', realizada por ` +
  "Letícia Pimentel Garcia, estudante de Ciência da Computação da Universidade de Brasília, sob " +
  "orientação do Prof. Díbio Leandro Borges.\n\n" +
  "Objetivo: comparar a percepção de pessoas com a de um modelo de Inteligência Artificial sobre " +
  "diferentes áreas do Plano Piloto.\n\n" +
  "Procedimento: você confirmará que tem 18 anos ou mais e depois comparará pares de " +
  "fotos de ruas de Brasília. A participação leva cerca de 5 minutos.\n\n" +
  "Riscos e benefícios: não há riscos conhecidos nem benefícios diretos para os participantes.\n\n" +
  "Anonimato: não serão coletados dados pessoais que permitam identificar os participantes. As " +
  "respostas ficam associadas apenas a um código gerado aleatoriamente.\n\n" +
  "Proteção de dados: a pesquisa segue a Lei Geral de Proteção de Dados (Lei nº 13.709/2018). São " +
  "registradas apenas as escolhas feitas em cada comparação, o horário de cada resposta e um código " +
  "gerado aleatoriamente pelo navegador. Não são registrados nome, e-mail, telefone, endereço IP, " +
  "localização ou qualquer outro dado que permita identificar você. Os serviços que hospedam o site " +
  "processam dados técnicos de conexão apenas para exibir a página, e esses dados não são acessados nem " +
  "usados pela pesquisa. As respostas ficam armazenadas em servidores de nuvem e são usadas " +
  "exclusivamente para fins acadêmicos.\n\n" +
  "Participação voluntária: você pode desistir a qualquer momento, apenas fechando a página. Como as " +
  "respostas são anônimas, não é possível identificar e excluir respostas já enviadas.\n\n" +
  "Uso dos dados: as respostas serão utilizadas exclusivamente para fins acadêmicos.\n\n" +
  "Contato: em caso de dúvidas, entre em contato com leticia.garcia@aluno.unb.br.\n\n" +
  "Ao marcar a caixa abaixo, você declara ter 18 anos ou mais e concordar em participar.";

// As chaves precisam bater com DIMENSOES em back_end/app.py.
export const DIMENSOES = {
  safer: "Qual destes lugares parece mais seguro?",
  livelier: "Qual destes lugares parece ter mais vida?",
  wealthier: "Qual destes lugares parece uma área mais nobre?",
  more_beautiful: "Qual destes lugares parece mais bonito?",
  more_boring: "Qual destes lugares parece mais entediante?",
  more_depressing: "Qual destes lugares parece mais deprimente?",
  abrigo: "Em qual destes lugares você se sentiria mais protegido(a) / abrigado(a)?",
  caminhabilidade: "Em qual destes lugares seria melhor caminhar?",
};
