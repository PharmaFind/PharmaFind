package com.pharmafind.service;

import com.pharmafind.model.*;
import com.pharmafind.repository.*;
import com.pharmafind.repository.HistoricoRepository.Registro;
import java.math.BigDecimal;
import java.time.*;
import java.util.*;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.Test;
import static org.junit.jupiter.api.Assertions.*;
import static org.mockito.Mockito.*;

class HistoricoServiceTest {
    MedicamentoService medicamentos = mock(MedicamentoService.class);
    FarmaciaRepository farmacias = mock(FarmaciaRepository.class);
    HistoricoRepository repository = mock(HistoricoRepository.class);
    HistoricoService service;
    @BeforeEach void configurar() {
        service = new HistoricoService(medicamentos, farmacias, repository,
                Clock.fixed(Instant.parse("2026-11-15T15:00:00Z"), ZoneId.of("America/Sao_Paulo")));
        when(medicamentos.buscarPorId("1")).thenReturn(Optional.of(new Medicamento(1,"A","A","A","500 mg","A","20 comprimidos")));
        when(farmacias.buscarPorIds(List.of(2))).thenReturn(List.of(new Farmacia(2,"B","B",null,null,null,null,null,null)));
        when(repository.existeOferta(1,2)).thenReturn(true);
    }
    Registro r(int farmacia, String data, String preco) { return new Registro(farmacia, LocalDate.parse(data), new BigDecimal(preco)); }
    void dados(Registro... registros) {
        when(repository.buscar(eq(1), any(), any())).thenReturn(List.of(registros));
    }
    @Test void calculaExemploSolicitadoESelecionaUltimoMensalComPesoIgual() {
        dados(r(2,"2026-06-01","18"),r(2,"2026-07-01","17"),r(2,"2026-08-01","15"),
            r(2,"2026-09-01","13"),r(2,"2026-10-01","15"),r(2,"2026-11-01","14"),
            r(3,"2026-11-01","99"),r(3,"2026-11-02","16"),r(4,"2026-11-01","16.50"));
        var d=service.consultar("1","2");
        assertEquals(new BigDecimal("15.50"),d.meses().get(5).media());
        assertEquals(3,d.meses().get(5).quantidadeFarmacias());
        assertEquals(new BigDecimal("-6.67"),d.indicadores().ultimoMes().diferencaPercentual());
        assertEquals(new BigDecimal("-1"),d.indicadores().ultimoMes().diferencaMonetaria());
        assertEquals(new BigDecimal("-22.22"),d.indicadores().periodo().diferencaPercentual());
        assertEquals(new BigDecimal("-9.68"),d.indicadores().diferencaMedia().diferencaPercentual());
        assertEquals("abaixo",d.meses().get(5).classificacao());
        assertEquals(new BigDecimal("13"),d.indicadores().menorPreco().preco());
        assertTrue(d.meses().get(5).parcial());
        verify(repository).buscar(1,LocalDate.parse("2026-06-01"),LocalDate.parse("2026-11-15"));
    }
    @Test void naoComparaMesesNaoConsecutivosEMinimoPodeSerIntramensal() {
        dados(r(2,"2026-06-05","4"),r(2,"2026-06-20","10"),r(2,"2026-11-01","12"));
        var d=service.consultar("1","2");
        assertNull(d.indicadores().ultimoMes());
        assertEquals(new BigDecimal("20.00"),d.indicadores().periodo().diferencaPercentual());
        assertEquals(new BigDecimal("4"),d.indicadores().menorPreco().preco());
        assertNull(d.meses().get(1).preco()); assertNull(d.meses().get(1).media());
    }
    @Test void vazioEInsuficienteNaoInventamVariacao() {
        dados(); var vazio=service.consultar("1","2");
        assertEquals("vazio",vazio.status()); assertNull(vazio.indicadores().periodo()); assertNull(vazio.indicadores().menorPreco());
        dados(r(2,"2026-11-01","10"),r(2,"2026-11-02","11"));
        var unico=service.consultar("1","2");
        assertEquals("insuficiente",unico.status()); assertNull(unico.indicadores().periodo());
        assertEquals("igual",unico.meses().get(5).classificacao());
    }
    @Test void ignoraInvalidosEFuturo() {
        dados(r(2,"2026-11-01","0"),r(2,"2026-11-02","-1"),r(2,"2026-12-01","5"),r(2,"2026-05-01","3"));
        assertEquals("vazio",service.consultar("1","2").status());
    }
    @Test void mediaExataEvitaArredondamentoIntermediarioNoPercentual() {
        dados(r(2,"2026-11-01","1"),r(3,"2026-11-01","1"),r(4,"2026-11-01","2"));
        var mes=service.consultar("1","2").meses().get(5);
        assertEquals(new BigDecimal("1.33"),mes.media());
        assertEquals(new BigDecimal("-25.00"),mes.diferencaPercentual());
    }
    @Test void altaTemporalPodePermanecerAbaixoDaMedia() {
        dados(r(2,"2026-10-01","5"),r(2,"2026-11-01","6"),r(3,"2026-11-01","10"));
        var d=service.consultar("1","2");
        assertEquals("alta",d.indicadores().ultimoMes().classificacao()); assertEquals("abaixo",d.meses().get(5).classificacao());
    }
    @Test void viradaDeAnoOrdenaSeisMeses() {
        service=new HistoricoService(medicamentos,farmacias,repository,Clock.fixed(Instant.parse("2027-01-01T02:00:00Z"),ZoneId.of("America/Sao_Paulo")));
        dados(); var d=service.consultar("1","2");
        assertEquals("2026-07",d.meses().getFirst().mes()); assertEquals("2026-12",d.meses().getLast().mes());
        assertFalse(d.meses().getLast().parcial());
        service=new HistoricoService(medicamentos,farmacias,repository,Clock.fixed(Instant.parse("2027-01-02T15:00:00Z"),ZoneId.of("America/Sao_Paulo")));
        assertEquals("2026-08",service.consultar("1","2").meses().getFirst().mes());
    }
    @Test void idsInvalidosFalhamAntesDeConsultarBanco() {
        for(String v:Arrays.asList(null,"0","-1","abc","2147483648")) assertThrows(MedicamentoService.ParametroInvalidoException.class,()->service.consultar("1",v));
        verifyNoInteractions(repository);
    }
    @Test void diferenciaAusenciaMedicamentoFarmaciaEOferta() {
        assertThrows(MedicamentoService.MedicamentoNaoEncontradoException.class,()->service.consultar("99","2"));
        assertEquals("FARMACIA_NAO_ENCONTRADA",assertThrows(HistoricoService.NaoEncontradoException.class,()->service.consultar("1","99")).codigo());
        when(repository.existeOferta(1,2)).thenReturn(false);
        assertEquals("OFERTA_NAO_ENCONTRADA",assertThrows(HistoricoService.NaoEncontradoException.class,()->service.consultar("1","2")).codigo());
    }
}
