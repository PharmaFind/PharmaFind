package com.pharmafind.service;

import com.pharmafind.dto.ComparacaoRequest;
import com.pharmafind.model.Farmacia;
import com.pharmafind.model.Medicamento;
import com.pharmafind.model.Oferta;
import com.pharmafind.repository.FarmaciaRepository;
import com.pharmafind.repository.MedicamentoRepository;
import com.pharmafind.repository.OfertaRepository;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertNull;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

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

        var resposta = new ComparacaoService(medicamentoService, ofertas, farmacias, new MotorComparacao())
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

        var farmacia = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao()).comparar("1001", null).ofertasDisponiveis().getFirst().farmacia();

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

        var resposta = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao()).comparar("1001", new ComparacaoRequest("distancia", null));

        assertEquals("distancia", resposta.ordenacaoSolicitada());
        assertEquals("preco", resposta.ordenacaoAplicada());
        assertEquals("nao_informada", resposta.localizacao().status());
        org.junit.jupiter.api.Assertions.assertTrue(resposta.avisos().stream()
                .anyMatch(aviso -> aviso.contains("U05")));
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
        ComparacaoService service = new ComparacaoService(new MedicamentoService(medicamentos), ofertas, farmacias,
                new MotorComparacao());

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

}
