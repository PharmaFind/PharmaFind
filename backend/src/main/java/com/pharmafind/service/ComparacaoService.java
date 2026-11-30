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
import java.util.Comparator;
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
    private final LocalizacaoService localizacaoService;
    private final DistanciaService distanciaService;

    public ComparacaoService(MedicamentoService medicamentoService, OfertaRepository ofertaRepository,
                             FarmaciaRepository farmaciaRepository, MotorComparacao motor,
                             LocalizacaoService localizacaoService, DistanciaService distanciaService) {
        this.medicamentoService = medicamentoService;
        this.ofertaRepository = ofertaRepository;
        this.farmaciaRepository = farmaciaRepository;
        this.motor = motor;
        this.localizacaoService = localizacaoService;
        this.distanciaService = distanciaService;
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
        LocalizacaoService.Resultado localizacao = localizacaoService.resolver(
                requisicao == null ? null : requisicao.localizacao());
        boolean distanciaCalculavel = "calculavel".equals(localizacao.status());
        boolean solicitarDistancia = ordenacaoSolicitada.equals("distancia");

        List<ComparacaoResponse.OfertaResponse> disponiveisMapeadas =
                mapear(calculo.ofertasDisponiveis(), farmacias, calculo.menorPreco(), localizacao);
        List<ComparacaoResponse.OfertaResponse> indisponiveisMapeadas =
                mapear(calculo.ofertasIndisponiveis(), farmacias, calculo.menorPreco(), localizacao);
        boolean existeDistanciaDisponivel = disponiveisMapeadas.stream()
                .anyMatch(oferta -> oferta.distanciaKm() != null);
        boolean existeDistanciaExibivel = existeDistanciaDisponivel || indisponiveisMapeadas.stream()
                .anyMatch(oferta -> oferta.distanciaKm() != null);
        boolean distanciaRealmenteAplicavel = distanciaCalculavel && existeDistanciaDisponivel;
        String ordenacaoAplicada = solicitarDistancia && distanciaRealmenteAplicavel ? "distancia" : "preco";

        List<ComparacaoResponse.OfertaResponse> ofertasDisponiveis = "distancia".equals(ordenacaoAplicada)
                ? ordenar(disponiveisMapeadas, "distancia") : disponiveisMapeadas;
        List<ComparacaoResponse.OfertaResponse> ofertasIndisponiveis = "distancia".equals(ordenacaoAplicada)
                ? ordenar(indisponiveisMapeadas, "distancia") : indisponiveisMapeadas;

        List<String> avisos = new ArrayList<>();
        avisos.add("Ofertas demonstrativas: farmácias e preços fictícios.");
        avisos.add("Preço e disponibilidade podem mudar após a data informada.");
        if ("nao_mapeado".equals(localizacao.status())) {
            avisos.add("CEP não contemplado na base de testes. Exibindo preços sem distância.");
        } else if (solicitarDistancia && "nao_informada".equals(localizacao.status())) {
            avisos.add("Localização não informada. Exibindo resultados por preço.");
        } else if (solicitarDistancia && distanciaCalculavel && !existeDistanciaDisponivel) {
            avisos.add("Nenhuma oferta disponível possui distância conhecida. Exibindo resultados por preço.");
        }
        if (distanciaCalculavel && existeDistanciaExibivel) {
            avisos.add("Distância aproximada em linha reta; não representa rota ou tempo de viagem.");
        }
        if (ofertas.isEmpty()) {
            avisos.add("Nenhuma oferta cadastrada para este medicamento.");
        } else if (calculo.totalDisponiveis() == 0) {
            avisos.add("Há ofertas cadastradas, mas nenhuma está disponível.");
        }

        return new ComparacaoResponse(
                MedicamentoResponse.from(medicamento),
                new ComparacaoResponse.Localizacao(localizacao.origem(), localizacao.status()),
                ordenacaoSolicitada,
                ordenacaoAplicada,
                new ComparacaoResponse.Resumo(calculo.totalOfertas(), calculo.totalDisponiveis(),
                        calculo.menorPreco(), calculo.mediaPreco(), calculo.economiaPotencial()),
                ofertasDisponiveis,
                ofertasIndisponiveis,
                avisos);
    }

    private List<ComparacaoResponse.OfertaResponse> mapear(List<Oferta> ofertas, Map<Integer, Farmacia> farmacias,
                                                            BigDecimal menorPreco,
                                                            LocalizacaoService.Resultado localizacao) {
        return ofertas.stream().map(oferta -> {
            Farmacia farmacia = farmacias.get(oferta.farmaciaId());
            BigDecimal distanciaKm = localizacao.status().equals("calculavel")
                    ? distanciaService.calcularParaFarmacia(
                            localizacao.latitude(), localizacao.longitude(), farmacia)
                    : null;
            return new ComparacaoResponse.OfertaResponse(
                    oferta.id(), oferta.farmaciaId(),
                    new ComparacaoResponse.FarmaciaResponse(farmacia.nome(), farmacia.endereco(), farmacia.cep(),
                            farmacia.horarioAbertura() == null ? null : farmacia.horarioAbertura().format(HORARIO),
                            farmacia.horarioFechamento() == null ? null : farmacia.horarioFechamento().format(HORARIO)),
                    oferta.preco(), oferta.disponivel(),
                    oferta.dataAtualizacao() == null ? null : oferta.dataAtualizacao().atOffset(ZoneOffset.UTC),
                    distanciaKm, MotorComparacao.eMenorPreco(oferta, menorPreco));
        }).toList();
    }

    private List<ComparacaoResponse.OfertaResponse> ordenar(
            List<ComparacaoResponse.OfertaResponse> ofertas, String ordenacaoAplicada) {
        if (!"distancia".equals(ordenacaoAplicada)) return ofertas;
        Comparator<ComparacaoResponse.OfertaResponse> porDistancia = Comparator
                .comparing(ComparacaoResponse.OfertaResponse::distanciaKm,
                        Comparator.nullsLast(BigDecimal::compareTo))
                .thenComparingInt(ComparacaoResponse.OfertaResponse::farmaciaId)
                .thenComparingInt(ComparacaoResponse.OfertaResponse::ofertaId);
        return ofertas.stream().sorted(porDistancia).toList();
    }
}
