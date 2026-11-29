package com.pharmafind.service;

import com.pharmafind.model.Farmacia;
import org.springframework.stereotype.Service;

import java.math.BigDecimal;
import java.math.RoundingMode;

@Service
public class DistanciaService {

    private static final double RAIO_DA_TERRA_KM = 6371.0088;

    public BigDecimal calcular(BigDecimal latitudeOrigem, BigDecimal longitudeOrigem,
                               BigDecimal latitudeDestino, BigDecimal longitudeDestino) {
        if (!coordenadasValidas(latitudeOrigem, longitudeOrigem)
                || !coordenadasValidas(latitudeDestino, longitudeDestino)) {
            return null;
        }

        double lat1 = Math.toRadians(latitudeOrigem.doubleValue());
        double lon1 = Math.toRadians(longitudeOrigem.doubleValue());
        double lat2 = Math.toRadians(latitudeDestino.doubleValue());
        double lon2 = Math.toRadians(longitudeDestino.doubleValue());
        double deltaLat = lat2 - lat1;
        double deltaLon = lon2 - lon1;

        double haversine = Math.pow(Math.sin(deltaLat / 2), 2)
                + Math.cos(lat1) * Math.cos(lat2) * Math.pow(Math.sin(deltaLon / 2), 2);
        haversine = Math.max(0, Math.min(1, haversine));
        double distancia = 2 * RAIO_DA_TERRA_KM * Math.asin(Math.sqrt(haversine));
        return BigDecimal.valueOf(distancia).setScale(2, RoundingMode.HALF_UP);
    }

    public BigDecimal calcularParaFarmacia(BigDecimal latitudeOrigem, BigDecimal longitudeOrigem,
                                           Farmacia farmacia) {
        if (farmacia == null) return null;
        return calcular(latitudeOrigem, longitudeOrigem, farmacia.latitude(), farmacia.longitude());
    }

    public boolean coordenadasValidas(BigDecimal latitude, BigDecimal longitude) {
        return latitude != null && longitude != null
                && latitude.compareTo(BigDecimal.valueOf(-90)) >= 0
                && latitude.compareTo(BigDecimal.valueOf(90)) <= 0
                && longitude.compareTo(BigDecimal.valueOf(-180)) >= 0
                && longitude.compareTo(BigDecimal.valueOf(180)) <= 0;
    }
}
