package com.erpstock.stock.configuration;

public class ValeurInvalideException extends RuntimeException {

    public ValeurInvalideException(String message) {
        super(message);
    }
}