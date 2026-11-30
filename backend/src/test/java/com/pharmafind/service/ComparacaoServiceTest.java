package com.pharmafind.service;

import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.model.Farmacia;
import com.pharmafind.model.Medicamento;
import com.pharmafind.model.Oferta;
import com.pharmafind.repository.FarmaciaRepository;
import com.pharmafind.repository.MedicamentoRepository;
import com.pharmafind.repository.OfertaRepository;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.spy;
import static org.mockito.Mockito.times;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;
import static org.mockito.ArgumentMatchers.any;

class ComparacaoServiceTest {

    @Test
    void consultaOfertasDoIdExatoEIgnoraQualquerRegistroAlheio() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        MedicamentoService medicamentoService = new MedicamentoService(medicamentos);
        OfertaRepository ofertas = mock(OfertaRepository.class);
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        Medicamento selecionado = new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                "500 mg", "Descrição", "20 comprimidos");
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(selecionado));
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2001, new BigDecimal("8.00"), true, null),
                new Oferta(2, 1002, 2002, new BigDecimal("0.01"), true, null)));
        when(farmacias.buscarPorIds(List.of(2001))).thenReturn(List.of(
                new Farmacia(2001, "Farmácia A", "Endereço", null, null, null, null, null, null)));

        var resposta = new ComparacaoService(medicamentoService, ofertas, farmacias, new MotorComparacao(),
                new LocalizacaoService(new ObjectMapper(), new DistanciaService()), new DistanciaService())
                .comparar("1001", new ComparacaoRequest("preco", null));

        assertEquals(1, resposta.resumo().totalOfertas());
        assertEquals(new BigDecimal("8.00"), resposta.resumo().menorPreco());
        assertEquals(List.of(1), resposta.ofertasDisponiveis().stream()
                .map(com.pharmafind.dto.ComparacaoResponse.OfertaResponse::ofertaId).toList());
        verify(ofertas).listarPorMedicamentoId(1001);
    }

    @Test
    void horariosComSegundosSaoExibidosEmHorasEMinutos() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2001, new BigDecimal("8.99"), true, null)));
        when(farmacias.buscarPorIds(List.of(2001))).thenReturn(List.of(
                new Farmacia(2001, "Farmácia A", "Endereço", null, null, null,
                        java.time.LocalTime.of(8, 15, 30), java.time.LocalTime.of(20, 45, 59), null)));

        var distancia = new DistanciaService();
        var farmacia = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", null).ofertasDisponiveis().getFirst().farmacia();

        assertEquals("08:15", farmacia.horarioAbertura());
        assertEquals("20:45", farmacia.horarioFechamento());
    }

    @Test
    void localizacaoEFiltroPorDistanciaSaoInformadosComoPendenteDeU05() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of());

        var distancia = new DistanciaService();
        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia", null));

        assertEquals("distancia", resposta.ordenacaoSolicitada());
        assertEquals("preco", resposta.ordenacaoAplicada());
        assertEquals("nao_informada", resposta.localizacao().status());
        assertTrue(resposta.avisos().stream()
                .anyMatch(aviso -> aviso.contains("Localização não informada")));
    }

    @Test
    void diferenciaMedicamentoSemOfertasDeOfertasTodasIndisponiveis() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of());
        var distancia = new DistanciaService();
        ComparacaoService service = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia);

        var semOfertas = service.comparar("1001", null);
        assertEquals(0, semOfertas.resumo().totalOfertas());
        assertNull(semOfertas.resumo().menorPreco());
        assertTrue(semOfertas.avisos().stream().anyMatch(aviso -> aviso.contains("Nenhuma oferta cadastrada")));

        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2001, new BigDecimal("8.00"), false, null)));
        when(farmacias.buscarPorIds(List.of(2001))).thenReturn(List.of(
                new Farmacia(2001, "Farmácia A", "Endereço", null, null, null, null, null, null)));
        var indisponiveis = service.comparar("1001", null);
        assertEquals(1, indisponiveis.resumo().totalOfertas());
        assertEquals(0, indisponiveis.resumo().totalDisponiveis());
        assertNull(indisponiveis.resumo().menorPreco());
        assertEquals(1, indisponiveis.ofertasIndisponiveis().size());
        assertTrue(indisponiveis.avisos().stream().anyMatch(aviso -> aviso.contains("nenhuma está disponível")));
    }

    @Test
    void cepMapeadoCalculaDistanciaEOrdenaProximidade() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2003, new BigDecimal("8.99"), true, null),
                new Oferta(2, 1001, 2001, new BigDecimal("10.99"), true, null),
                new Oferta(3, 1001, 2004, new BigDecimal("12.00"), true, null)));
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(farmacias.buscarPorIds(List.of(2003, 2001, 2004))).thenReturn(List.of(
                new Farmacia(2001, "Ponte Alta", "A", null,
                        new BigDecimal("-15.9960000"), new BigDecimal("-48.0560000"), null, null, null),
                new Farmacia(2003, "Recanto", "C", null,
                        new BigDecimal("-15.9190000"), new BigDecimal("-48.0830000"), null, null, null),
                new Farmacia(2004, "Sem coordenadas", "D", null, null, null, null, null, null)));

        var distancia = new DistanciaService();
        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia",
                        new ComparacaoRequest.Localizacao("cep", "72429-005", null, null)));

        assertEquals("calculavel", resposta.localizacao().status());
        assertEquals("distancia", resposta.ordenacaoAplicada());
        assertEquals(List.of(2001, 2003, 2004),
                resposta.ofertasDisponiveis().stream().map(oferta -> oferta.farmaciaId()).toList());
        assertNull(resposta.ofertasDisponiveis().getLast().distanciaKm());
        assertEquals(new BigDecimal("8.99"), resposta.resumo().menorPreco());
    }

    @Test
    void cepNaoMapeadoMantemPrecoSemDistancia() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of());
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        var distancia = new DistanciaService();

        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia",
                        new ComparacaoRequest.Localizacao("cep", "99999-999", null, null)));

        assertEquals("nao_mapeado", resposta.localizacao().status());
        assertEquals("preco", resposta.ordenacaoAplicada());
        assertTrue(resposta.avisos().stream().anyMatch(aviso -> aviso.contains("não contemplado")));
    }

    @Test
    void gpsValidoCalculaDistanciaSemPersistencia() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2001, new BigDecimal("8.99"), true, null)));
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(farmacias.buscarPorIds(List.of(2001))).thenReturn(List.of(
                new Farmacia(2001, "Ponte Alta", "A", null,
                        new BigDecimal("-15.9960000"), new BigDecimal("-48.0560000"), null, null, null)));
        var distancia = new DistanciaService();

        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia",
                        new ComparacaoRequest.Localizacao("gps",
                                null, new BigDecimal("-15.9932"), new BigDecimal("-48.0534"))));

        assertEquals("gps", resposta.localizacao().origem());
        assertEquals("calculavel", resposta.localizacao().status());
        assertTrue(resposta.ofertasDisponiveis().getFirst().distanciaKm().compareTo(BigDecimal.ZERO) >= 0);
    }

    @Test
    void distanciaEmpatadaDesempataPorFarmacia() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2003, new BigDecimal("8.99"), true, null),
                new Oferta(2, 1001, 2001, new BigDecimal("10.99"), true, null)));
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        when(farmacias.buscarPorIds(List.of(2003, 2001))).thenReturn(List.of(
                new Farmacia(2001, "Farmácia A", "A", null,
                        new BigDecimal("-15.9932000"), new BigDecimal("-48.0534000"), null, null, null),
                new Farmacia(2003, "Farmácia C", "C", null,
                        new BigDecimal("-15.9932000"), new BigDecimal("-48.0534000"), null, null, null)));
        var distancia = new DistanciaService();

        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia",
                        new ComparacaoRequest.Localizacao("gps", null,
                                new BigDecimal("-15.9932"), new BigDecimal("-48.0534"))));

        assertEquals(List.of(2001, 2003),
                resposta.ofertasDisponiveis().stream().map(oferta -> oferta.farmaciaId()).toList());
    }

    @Test
    void distanciaSoDeOfertaIndisponivelNaoHabilitaRankingEReaproveitaMapeamento() {
        MedicamentoRepository medicamentos = mock(MedicamentoRepository.class);
        when(medicamentos.buscarPorId(1001)).thenReturn(java.util.Optional.of(
                new Medicamento(1001, "Dipirona", "Dipirona", "Analgésico",
                        "500 mg", "Descrição", "20 comprimidos")));
        OfertaRepository ofertas = mock(OfertaRepository.class);
        when(ofertas.listarPorMedicamentoId(1001)).thenReturn(List.of(
                new Oferta(1, 1001, 2004, new BigDecimal("9.00"), true, null),
                new Oferta(2, 1001, 2001, new BigDecimal("7.00"), false, null)));
        FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
        Farmacia semCoordenadas = new Farmacia(2004, "Sem coordenadas", "D", null,
                null, null, null, null, null);
        Farmacia comCoordenadas = new Farmacia(2001, "Ponte Alta", "A", null,
                new BigDecimal("-15.9960000"), new BigDecimal("-48.0560000"), null, null, null);
        when(farmacias.buscarPorIds(List.of(2004, 2001))).thenReturn(List.of(semCoordenadas, comCoordenadas));

        DistanciaService distancia = spy(new DistanciaService());
        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao(), new LocalizacaoService(new ObjectMapper(), distancia), distancia)
                .comparar("1001", new ComparacaoRequest("distancia",
                        new ComparacaoRequest.Localizacao("gps", null,
                                new BigDecimal("-15.9932"), new BigDecimal("-48.0534"))));

        assertEquals("preco", resposta.ordenacaoAplicada());
        assertNull(resposta.ofertasDisponiveis().getFirst().distanciaKm());
        assertTrue(resposta.ofertasIndisponiveis().getFirst().distanciaKm() != null);
        assertTrue(resposta.avisos().stream()
                .anyMatch(aviso -> aviso.contains("Nenhuma oferta disponível possui distância conhecida")));
        assertTrue(resposta.avisos().stream()
                .anyMatch(aviso -> aviso.contains("linha reta")));
        verify(distancia, times(2)).calcularParaFarmacia(
                any(BigDecimal.class), any(BigDecimal.class), any(Farmacia.class));
    }

}
