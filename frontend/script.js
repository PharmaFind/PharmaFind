const locationPopup = document.getElementById('locPopup');
const cepBox = document.getElementById('cepBox');

const locOpen = document.getElementById('locOpen');
const locClose = document.getElementById('locClose');
const decline = document.getElementById('decline');
const allow = document.getElementById('allow');

const cepOpen = document.getElementById('cepOpen');
const cepClose = document.getElementById('cepClose');
const cepInput = document.getElementById('cepInput');
const saveCep = document.getElementById('saveCep');
const locationStatus = document.getElementById('locationStatus');
const removeLocation = document.getElementById('removeLocation');

let fundoInerte = [];
let versaoSolicitacaoLocalizacao = 0;
const CEP_SESSAO_KEY = 'pharmafindCep';

function atualizarEstadoLocalizacao(localizacao) {
  if (locationStatus) {
    if (!localizacao) {
      locationStatus.textContent = document.getElementById('searchInput')
        ? 'Sem localização aplicada; a comparação por preço funciona normalmente.'
        : 'CEP opcional aqui; o GPS pode ser autorizado na tela de consulta.';
    } else if (localizacao.origem === 'cep') {
      locationStatus.textContent = `CEP ${localizacao.cep} aplicado.`;
    } else {
      locationStatus.textContent = 'GPS aplicado nesta página; a localização precisa não será armazenada.';
    }
  }
  if (removeLocation) removeLocation.hidden = !localizacao;
}

function limparCepDaSessao() {
  try {
    window.sessionStorage.removeItem(CEP_SESSAO_KEY);
    return true;
  } catch {
    return false;
  }
}

function salvarCepNaSessao(cep) {
  try {
    window.sessionStorage.setItem(CEP_SESSAO_KEY, cep);
    return true;
  } catch {
    return false;
  }
}

function restaurarCepDaSessao() {
  try {
    const cep = window.sessionStorage.getItem(CEP_SESSAO_KEY);
    if (!cep) return null;
    if (!/^\d{8}$/.test(cep)) {
      window.sessionStorage.removeItem(CEP_SESSAO_KEY);
      criarAvisoAcessivel('O CEP salvo na sessão era inválido e foi removido.');
      return null;
    }
    return { origem: 'cep', cep: `${cep.slice(0, 5)}-${cep.slice(5)}` };
  } catch {
    criarAvisoAcessivel('Não foi possível recuperar o CEP desta sessão.');
    return null;
  }
}

function publicarLocalizacao(localizacao, mensagem) {
  window.pharmafindLocalizacao = localizacao;
  if (cepInput) cepInput.value = localizacao?.origem === 'cep' ? localizacao.cep : '';
  atualizarEstadoLocalizacao(localizacao);
  window.dispatchEvent(new CustomEvent('pharmafind-location-change', { detail: localizacao }));
  if (mensagem) criarAvisoAcessivel(mensagem);
}

function criarAvisoAcessivel(mensagem) {
  let aviso = document.getElementById('toastStatus');

  if (!aviso) {
    aviso = document.createElement('div');
    aviso.id = 'toastStatus';
    aviso.className = 'toast-status';
    aviso.setAttribute('role', 'status');
    aviso.setAttribute('aria-live', 'polite');
    document.body.appendChild(aviso);
  }

  aviso.textContent = mensagem;
  aviso.hidden = false;

  window.clearTimeout(criarAvisoAcessivel.timer);
  criarAvisoAcessivel.timer = window.setTimeout(() => {
    aviso.hidden = true;
  }, 5000);
}

if (locationPopup) {
  locationPopup.setAttribute('role', 'dialog');
  locationPopup.setAttribute('aria-modal', 'true');
  locationPopup.setAttribute('aria-label', 'Permissão de localização');
}

if (cepBox) {
  cepBox.setAttribute('role', 'dialog');
  cepBox.setAttribute('aria-modal', 'false');
  cepBox.setAttribute('aria-label', 'Informar CEP');
}

function fecharPopupLocalizacao() {
  if (!locationPopup) return;
  locationPopup.hidden = true;
  fundoInerte.forEach(([elemento, inerte]) => { elemento.inert = inerte; });
  fundoInerte = [];
  locOpen?.focus();
}

if (locOpen && locationPopup) {
  locOpen.addEventListener('click', () => {
    if (!document.getElementById('searchInput')) {
      pesquisarMedicamentoNaConsulta();
      return;
    }
    if (!locationPopup.hidden) return;
    if (cepBox) cepBox.hidden = true;
    locationPopup.hidden = false;
    // Também funciona na página em que o diálogo está dentro de main.
    let ramo = locationPopup;
    while (ramo.parentElement) {
      for (const elemento of ramo.parentElement.children) {
        if (elemento !== ramo) {
          fundoInerte.push([elemento, elemento.inert]);
          elemento.inert = true;
        }
      }
      ramo = ramo.parentElement;
      if (ramo === document.body) break;
    }
    locClose?.focus();
  });
}

if (locClose) locClose.addEventListener('click', fecharPopupLocalizacao);
if (decline) {
  decline.addEventListener('click', () => {
    versaoSolicitacaoLocalizacao += 1;
    const cepLimpo = limparCepDaSessao();
    fecharPopupLocalizacao();
    publicarLocalizacao(null, `Continuando sem localização. A comparação por preço permanece disponível.${
      cepLimpo ? '' : ' Não foi possível remover o CEP salvo da sessão.'
    }`);
  });
}

if (allow) {
  allow.addEventListener('click', () => {
    const versao = ++versaoSolicitacaoLocalizacao;
    fecharPopupLocalizacao();
    const cepLimpo = limparCepDaSessao();
    const complementar = cepLimpo ? '' : ' O CEP salvo não pôde ser removido da sessão.';
    const avisar = (mensagem) => `${mensagem}${complementar}`;
    publicarLocalizacao(null, 'Solicitando localização. A comparação continua sem posição até a resposta do GPS.');

    if (!navigator.geolocation) {
      if (versao === versaoSolicitacaoLocalizacao) {
        publicarLocalizacao(null, avisar('Localização indisponível. A consulta continua por preço.'));
      }
      return;
    }

    try {
      navigator.geolocation.getCurrentPosition(
        (posicao) => {
          if (versao !== versaoSolicitacaoLocalizacao) return;
          const { latitude, longitude } = posicao.coords;
          if (!Number.isFinite(latitude) || latitude < -90 || latitude > 90
              || !Number.isFinite(longitude) || longitude < -180 || longitude > 180) {
            publicarLocalizacao(null, avisar('O GPS retornou coordenadas inválidas. A consulta continua por preço.'));
            return;
          }
          publicarLocalizacao({
            origem: 'gps',
            latitude,
            longitude
          }, avisar('Localização autorizada. Distâncias aproximadas em linha reta serão exibidas.'));
        },
        (erro) => {
          if (versao !== versaoSolicitacaoLocalizacao) return;
          publicarLocalizacao(
            null,
            avisar(erro.code === 1
              ? 'GPS recusado. Você pode informar o CEP ou consultar normalmente.'
              : erro.code === 3
                ? 'Tempo de espera do GPS esgotado. Você pode informar o CEP ou consultar normalmente.'
                : 'GPS indisponível. Você pode informar o CEP ou consultar normalmente.')
          );
        },
        { enableHighAccuracy: false, timeout: 10000, maximumAge: 300000 }
      );
    } catch {
      if (versao === versaoSolicitacaoLocalizacao) {
        publicarLocalizacao(null, avisar('Não foi possível obter o GPS. A consulta continua por preço.'));
      }
    }
  });
}

if (removeLocation) {
  removeLocation.addEventListener('click', () => {
    versaoSolicitacaoLocalizacao += 1;
    const cepLimpo = limparCepDaSessao();
    publicarLocalizacao(null, `Localização removida. A comparação foi atualizada sem localização.${
      cepLimpo ? '' : ' O CEP salvo não pôde ser removido da sessão.'
    }`);
    cepOpen?.focus();
  });
}


if (cepOpen && cepBox) {
  cepOpen.addEventListener('click', () => {
    cepBox.hidden = false;
    cepInput?.focus();
  });
}

if (cepClose && cepBox) {
  cepClose.addEventListener('click', () => {
    cepBox.hidden = true;
    cepOpen?.focus();
  });
}

if (saveCep && cepInput && cepBox) {
  saveCep.addEventListener('click', () => {
    const entrada = cepInput.value.trim();
    const cep = entrada.replace(/\D/g, '');

    if (!/^\d{5}-?\d{3}$/.test(entrada) || cep.length !== 8) {
      criarAvisoAcessivel('CEP inválido. Use oito dígitos, com ou sem hífen: 00000-000.');
      cepInput.focus();
      return;
    }

    const cepFormatado = `${cep.substring(0, 5)}-${cep.substring(5)}`;
    cepInput.value = cepFormatado;
    cepBox.hidden = true;
    versaoSolicitacaoLocalizacao += 1;
    const cepSalvo = salvarCepNaSessao(cep);
    publicarLocalizacao(
      { origem: 'cep', cep: cepFormatado },
      cepSalvo
        ? `CEP ${cepFormatado} aplicado. O sistema verificará se está na base de testes.`
        : `CEP ${cepFormatado} aplicado nesta página, mas não pôde ser mantido ao navegar.`
    );
    cepOpen?.focus();
  });
}

window.pharmafindLocalizacao = restaurarCepDaSessao();
atualizarEstadoLocalizacao(window.pharmafindLocalizacao);
window.addEventListener('pagehide', () => {
  versaoSolicitacaoLocalizacao += 1;
  fecharPopupLocalizacao();
  if (cepBox) cepBox.hidden = true;
});
window.addEventListener('pageshow', (event) => {
  if (event.persisted) publicarLocalizacao(restaurarCepDaSessao());
});
if (locOpen && !document.getElementById('searchInput')) {
  locOpen.textContent = 'Usar GPS na consulta';
}


const mobileMenuButton = document.getElementById('mobileMenuButton');
const mobileMenu = document.getElementById('mobileMenu');

if (mobileMenuButton && mobileMenu) {
  mobileMenuButton.setAttribute('type', 'button');
  mobileMenuButton.setAttribute('aria-controls', 'mobileMenu');
  mobileMenuButton.setAttribute('aria-expanded', 'false');
  mobileMenuButton.setAttribute('aria-label', 'Abrir menu');

  mobileMenuButton.addEventListener('click', () => {
    const isOpen = mobileMenu.hidden;
    mobileMenu.hidden = !isOpen;
    mobileMenuButton.setAttribute('aria-expanded', String(isOpen));
    mobileMenuButton.setAttribute('aria-label', isOpen ? 'Fechar menu' : 'Abrir menu');
  });
}


const heroMedicineSearch = document.getElementById('heroMedicineSearch');
const heroSearchButton = document.getElementById('heroSearchButton');


function pesquisarMedicamentoNaConsulta() {
  const termo = heroMedicineSearch?.value.trim().slice(0, 100) || '';
  window.location.href = termo
    ? `consulta.html?termo=${encodeURIComponent(termo)}`
    : 'consulta.html';
}

if (heroSearchButton) heroSearchButton.addEventListener('click', pesquisarMedicamentoNaConsulta);
if (heroMedicineSearch) {
  heroMedicineSearch.addEventListener('keydown', (event) => {
    if (event.key === 'Enter') pesquisarMedicamentoNaConsulta();
  });
}

document.addEventListener('keydown', (event) => {
  if (event.key === 'Tab') {
    const dialogo = locationPopup && !locationPopup.hidden
      ? locationPopup
      : null;

    if (dialogo) {
      const focaveis = Array.from(dialogo.querySelectorAll(
        'button:not([disabled]), input:not([disabled]), [href], [tabindex]:not([tabindex="-1"])'
      )).filter((elemento) => !elemento.hidden);

      if (focaveis.length) {
        const primeiro = focaveis[0];
        const ultimo = focaveis[focaveis.length - 1];

        if (event.shiftKey && document.activeElement === primeiro) {
          event.preventDefault();
          ultimo.focus();
        } else if (!event.shiftKey && document.activeElement === ultimo) {
          event.preventDefault();
          primeiro.focus();
        }
      }
    }
  }

  if (event.key === 'Escape') {
    if (locationPopup && !locationPopup.hidden) {
      event.preventDefault();
      fecharPopupLocalizacao();
      return;
    }

    if (cepBox && !cepBox.hidden) {
      cepBox.hidden = true;
      cepOpen?.focus();
    }

    if (mobileMenu && mobileMenuButton && !mobileMenu.hidden) {
      mobileMenu.hidden = true;
      mobileMenuButton.setAttribute('aria-expanded', 'false');
      mobileMenuButton.setAttribute('aria-label', 'Abrir menu');
      mobileMenuButton.focus();
    }
  }
});

if (locationPopup) {
  locationPopup.addEventListener('click', (event) => {
    if (event.target === locationPopup) fecharPopupLocalizacao();
  });
}
