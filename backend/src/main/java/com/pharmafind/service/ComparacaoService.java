package com.pharmafind.service;

import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.dto.ComparacaoResponse;
import com.pharmafind.dto.MedicamentoResponse;
import com.pharmafind.model.Farmacia;
import com.pharmafind.model.Medicamento;
import com.pharmafind.model.Oferta;
import com.pharmafind.repository.FarmaciaRepository;
import com.pharmafind.repository.OfertaRepository;
import org.slf4j.Logger;
import org.slf4j.LoggerFactory;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.time.ZoneOffset;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.List;
import java.util.Map;
import java.util.function.Function;
import java.util.stream.Collectors;

@Service
public class ComparacaoService {

    private static final Logger LOG = LoggerFactory.getLogger(ComparacaoService.class);
    private static final DateTimeFormatter HORARIO = DateTimeFormatter.ofPattern("HH:mm");

    private final MedicamentoService medicamentoService;
    private final OfertaRepository ofertaRepository;
    private final FarmaciaRepository farmaciaRepository;
    private final MotorComparacao motor;

    public ComparacaoService(MedicamentoService medicamentoService, OfertaRepository ofertaRepository,
                             FarmaciaRepository farmaciaRepository, MotorComparacao motor) {
        this.medicamentoService = medicamentoService;
        this.ofertaRepository = ofertaRepository;
        this.farmaciaRepository = farmaciaRepository;
        this.motor = motor;
    }

    public ComparacaoResponse comparar(String id, ComparacaoRequest requisicao) {
        Medicamento medicamento = medicamentoService.buscarPorId(id)
                .orElseThrow(MedicamentoService.MedicamentoNaoEncontradoException::new);
        String ordenacaoSolicitada = requisicao == null || requisicao.ordenacao() == null
                ? "preco" : requisicao.ordenacao();
        if (!ordenacaoSolicitada.equals("preco") && !ordenacaoSolicitada.equals("distancia")) {
            throw new MedicamentoService.ParametroInvalidoException(
                    "A ordenação deve ser 'preco' ou 'distancia'.");
        }

        List<Oferta> ofertas = ofertaRepository.listarPorMedicamentoId(medicamento.id()).stream()
                .filter(oferta -> oferta.medicamentoId() == medicamento.id())
                .toList();
        ofertas.stream().filter(oferta -> !MotorComparacao.precoValido(oferta))
                .forEach(oferta -> LOG.warn("Oferta {} do medicamento {} tem preço inválido; excluída das métricas.",
                        oferta.id(), medicamento.id()));
        MotorComparacao.Resultado calculo = motor.calcular(ofertas);
        Map<Integer, Farmacia> farmacias = farmaciaRepository.buscarPorIds(ofertas.stream()
                        .map(Oferta::farmaciaId).distinct().toList())
                .stream().collect(Collectors.toMap(Farmacia::id, Function.identity()));

        List<String> avisos = new ArrayList<>();
        avisos.add("Ofertas demonstrativas: farmácias e preços fictícios.");
        avisos.add("Preço e disponibilidade podem mudar após a data informada.");
        if (ordenacaoSolicitada.equals("distancia") || requisicao != null && requisicao.localizacao() != null) {
            avisos.add("Localização e distância ainda não estão disponíveis; exibindo resultados por preço (U05).");
        }
        if (ofertas.isEmpty()) {
            avisos.add("Nenhuma oferta cadastrada para este medicamento.");
        } else if (calculo.totalDisponiveis() == 0) {
            avisos.add("Há ofertas cadastradas, mas nenhuma está disponível.");
        }

        return new ComparacaoResponse(
                MedicamentoResponse.from(medicamento),
                new ComparacaoResponse.Localizacao(null, "nao_informada"),
                ordenacaoSolicitada,
                "preco",
                new ComparacaoResponse.Resumo(calculo.totalOfertas(), calculo.totalDisponiveis(),
                        calculo.menorPreco(), calculo.mediaPreco(), calculo.economiaPotencial()),
                mapear(calculo.ofertasDisponiveis(), farmacias, calculo.menorPreco()),
                mapear(calculo.ofertasIndisponiveis(), farmacias, calculo.menorPreco()),
                avisos);
    }

    private List<ComparacaoResponse.OfertaResponse> mapear(List<Oferta> ofertas, Map<Integer, Farmacia> farmacias,
                                                            BigDecimal menorPreco) {
        return ofertas.stream().map(oferta -> {
            Farmacia farmacia = farmacias.get(oferta.farmaciaId());
            return new ComparacaoResponse.OfertaResponse(
                    oferta.id(), oferta.farmaciaId(),
                    new ComparacaoResponse.FarmaciaResponse(farmacia.nome(), farmacia.endereco(), farmacia.cep(),
                            farmacia.horarioAbertura() == null ? null : farmacia.horarioAbertura().format(HORARIO),
                            farmacia.horarioFechamento() == null ? null : farmacia.horarioFechamento().format(HORARIO)),
                    oferta.preco(), oferta.disponivel(),
                    oferta.dataAtualizacao() == null ? null : oferta.dataAtualizacao().atOffset(ZoneOffset.UTC),
                    null, MotorComparacao.eMenorPreco(oferta, menorPreco));
        }).toList();
    }
}
