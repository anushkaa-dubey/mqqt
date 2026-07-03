package com.demo;

public class Main {
    public static void main(String args[]) throws Exception {

        // Stores all active modules
        ModuleRegistry registry = new ModuleRegistry();

        // Starts MQTT Listener
        new MqttListener(registry);

        // Starts Publisher
        MqttPublisher publisher = new MqttPublisher();

        // Publish dummy data continuously
        while (true) {
            publisher.publishDummyData();
            Thread.sleep(5000);
        }
    }
}