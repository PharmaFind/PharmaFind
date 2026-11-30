package com.pharmafind.service;

import com.pharmafind.dto.HistoricoResponse;
import com.pharmafind.dto.HistoricoResponse.*;
import com.pharmafind.dto.MedicamentoResponse;
import com.pharmafind.repository.FarmaciaRepository;
import com.pharmafind.repository.HistoricoRepository;
import com.pharmafind.repository.HistoricoRepository.Registro;
import java.math.BigDecimal;
import java.math.RoundingMode;
import java.time.*;
import java.util.*;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

@Service
public class HistoricoService {
    private final MedicamentoService medicamentos;
    private final FarmaciaRepository farmacias;
    private final HistoricoRepository repository;
    private final Clock clock;

    @org.springframework.beans.factory.annotation.Autowired
    public HistoricoService(MedicamentoService medicamentos, FarmaciaRepository farmacias, HistoricoRepository repository) {
        this(medicamentos, farmacias, repository, Clock.system(ZoneId.of("America/Sao_Paulo")));
    }
    HistoricoService(MedicamentoService medicamentos, FarmaciaRepository farmacias, HistoricoRepository repository, Clock clock) {
        this.medicamentos = medicamentos; this.farmacias = farmacias; this.repository = repository; this.clock = clock;
    }
    public static class NaoEncontradoException extends RuntimeException {
        private final String codigo;
        public NaoEncontradoException(String codigo, String mensagem) { super(mensagem); this.codigo = codigo; }
        public String codigo() { return codigo; }
    }
    private int id(String valor) {
        try { int n = Integer.parseInt(valor); if (n > 0) return n; }
        catch (NumberFormatException ignored) { }
        throw new MedicamentoService.ParametroInvalidoException("Os IDs devem ser inteiros positivos.");
    }
    @Transactional(readOnly = true)
    public HistoricoResponse consultar(String medicamentoId, String farmaciaId) {
        int m = id(medicamentoId), f = id(farmaciaId);
        var medicamento = medicamentos.buscarPorId(medicamentoId)
                .orElseThrow(MedicamentoService.MedicamentoNaoEncontradoException::new);
        var farmacia = farmacias.buscarPorIds(List.of(f)).stream().findFirst()
                .orElseThrow(() -> new NaoEncontradoException("FARMACIA_NAO_ENCONTRADA", "Farmácia não encontrada."));
        if (!repository.existeOferta(m, f)) throw new NaoEncontradoException("OFERTA_NAO_ENCONTRADA", "Oferta não encontrada.");
        LocalDate hoje = LocalDate.now(clock);
        YearMonth atual = YearMonth.from(hoje), primeiro = atual.minusMonths(5);
        List<Registro> registros = repository.buscar(m, primeiro.atDay(1), hoje);
        Map<YearMonth, Map<Integer, Registro>> mensais = new HashMap<>();
        Registro minimo = null;
        for (Registro r : registros) {
            if (r.preco() == null || r.preco().signum() <= 0 || r.data() == null
                    || r.data().isBefore(primeiro.atDay(1)) || r.data().isAfter(hoje)) continue;
            mensais.computeIfAbsent(YearMonth.from(r.data()), k -> new HashMap<>())
                    .merge(r.farmaciaId(), r, (a, b) -> a.data().isAfter(b.data()) ? a : b);
            if (r.farmaciaId() == f && (minimo == null || r.preco().compareTo(minimo.preco()) < 0
                    || (r.preco().compareTo(minimo.preco()) == 0 && r.data().isBefore(minimo.data())))) minimo = r;
        }
        List<Mes> meses = new ArrayList<>();
        for (int i = 0; i < 6; i++) {
            YearMonth ym = primeiro.plusMonths(i);
            var amostra = mensais.getOrDefault(ym, Map.of());
            BigDecimal soma = amostra.values().stream().map(Registro::preco).reduce(BigDecimal.ZERO, BigDecimal::add);
            BigDecimal quantidade = BigDecimal.valueOf(amostra.size());
            BigDecimal media = amostra.isEmpty() ? null : soma.divide(quantidade, 2, RoundingMode.HALF_UP);
            BigDecimal preco = amostra.containsKey(f) ? amostra.get(f).preco() : null;
            // Diferença e percentual calculados contra a média exata (soma/n), sem arredondá-la antes.
            BigDecimal numerador = preco == null ? null : preco.multiply(quantidade).subtract(soma);
            BigDecimal diferenca = numerador == null ? null : numerador.divide(quantidade, 2, RoundingMode.HALF_UP);
            BigDecimal percentual = numerador == null ? null : numerador.multiply(BigDecimal.valueOf(100)).divide(soma, 2, RoundingMode.HALF_UP);
            meses.add(new Mes(ym.toString(), ym.equals(atual) && hoje.isBefore(ym.atEndOfMonth()), preco, media,
                    amostra.size(), diferenca, percentual, numerador == null ? "indisponivel" : classificar(numerador, "abaixo", "acima")));
        }
        var validos = meses.stream().filter(x -> x.preco() != null).toList();
        return new HistoricoResponse(MedicamentoResponse.from(medicamento), f, farmacia.nome(), primeiro.atDay(1), hoje,
                validos.isEmpty() ? "vazio" : validos.size() == 1 ? "insuficiente" : "disponivel", List.copyOf(meses),
                new Indicadores(variacao(meses.get(4), meses.get(5)), validos.size() < 2 ? null : variacao(validos.getFirst(), validos.getLast()),
                        minimo == null ? null : new Minimo(minimo.preco(), minimo.data()), meses.get(5)));
    }
    private Variacao variacao(Mes a, Mes b) {
        if (a.preco() == null || b.preco() == null || a.preco().signum() <= 0) return null;
        BigDecimal delta = b.preco().subtract(a.preco());
        return new Variacao(a.mes(), b.mes(), a.preco(), b.preco(), delta,
                delta.multiply(BigDecimal.valueOf(100)).divide(a.preco(), 2, RoundingMode.HALF_UP), classificar(delta, "queda", "alta"));
    }
    private String classificar(BigDecimal delta, String negativo, String positivo) {
        return delta.signum() < 0 ? negativo : delta.signum() > 0 ? positivo : "igual";
    }
}
