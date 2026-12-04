package com.erpstock.stock.configuration;

public class ParametreIntrouvableException extends RuntimeException {

    public ParametreIntrouvableException(String code) {
        super("Paramètre introuvable : " + code);
    }
}