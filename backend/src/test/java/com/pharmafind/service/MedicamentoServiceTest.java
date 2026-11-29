package com.pharmafind.service;

import com.pharmafind.model.Medicamento;
import com.pharmafind.repository.MedicamentoRepository;
import org.junit.jupiter.api.Test;

import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.mockito.Mockito.mock;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.verifyNoInteractions;
import static org.mockito.Mockito.when;

class MedicamentoServiceTest {

    @Test
    void normalizaTermoEConsultaRepositorioPersistido() {
        MedicamentoRepository repository = mock(MedicamentoRepository.class);
        Medicamento esperado = new Medicamento(1001, "Dipirona", "Dipirona sódica",
                "Analgésico", "500 mg", "Apresentação fictícia", "20 comprimidos");
        when(repository.buscarPorNome("Dipi")).thenReturn(List.of(esperado));

        MedicamentoService.ResultadoBusca resultado = new MedicamentoService(repository).buscar("  Dipi  ");

        assertEquals("Dipi", resultado.termo());
        assertEquals(List.of(esperado), resultado.medicamentos());
        verify(repository).buscarPorNome("Dipi");
    }

    @Test
    void rejeitaTermoAusenteVazioOuMaiorQueCemCaracteres() {
        MedicamentoRepository repository = mock(MedicamentoRepository.class);
        MedicamentoService service = new MedicamentoService(repository);

        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscar(null));
        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscar(" \t "));
        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscar("x".repeat(101)));
        verifyNoInteractions(repository);
    }

    @Test
    void idNumericoPositivoConsultaSomenteEsseId() {
        MedicamentoRepository repository = mock(MedicamentoRepository.class);
        Medicamento esperado = new Medicamento(1002, "Dipirona", "Dipirona sódica",
                "Analgésico", "1 g", "Apresentação fictícia", "10 comprimidos");
        when(repository.buscarPorId(1002)).thenReturn(Optional.of(esperado));

        assertEquals(Optional.of(esperado), new MedicamentoService(repository).buscarPorId("1002"));
        verify(repository).buscarPorId(1002);
    }

    @Test
    void rejeitaIdMalformadoOuNaoPositivo() {
        MedicamentoRepository repository = mock(MedicamentoRepository.class);
        MedicamentoService service = new MedicamentoService(repository);

        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscarPorId("abc"));
        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscarPorId("0"));
        assertThrows(MedicamentoService.ParametroInvalidoException.class, () -> service.buscarPorId("-1"));
        verifyNoInteractions(repository);
    }
}
