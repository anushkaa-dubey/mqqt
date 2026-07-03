package com.demo;

import com.fasterxml.jackson.databind.ObjectMapper;
import org.eclipse.paho.client.mqttv3.*;

public class MqttListener {

    private static final String BROKER = "tcp://localhost:1883";

    private final ModuleRegistry registry;
    private final ObjectMapper mapper = new ObjectMapper();

    public MqttListener(ModuleRegistry registry) throws Exception {

        this.registry = registry;

        MqttClient client =
                new MqttClient(BROKER, MqttClient.generateClientId());

        client.connect();

        System.out.println("Listener Connected to Mosquitto");

        client.subscribe("sites/#", (topic, message) -> {

            String json = new String(message.getPayload());

            System.out.println("\nMessage Received");
            System.out.println("Topic : " + topic);
            System.out.println("Payload : " + json);

            //JSON -> Payload Object
            Payload payload = mapper.readValue(json, Payload.class);

            // Topic
            int siteId = Integer.parseInt(topic.split("/")[1]);

            // Update Active Module Registry
            registry.updateModule(payload.getModuleId(), siteId);

            // Print Active Modules
            registry.printModules();

        });

        System.out.println("Subscribed to : sites/#");
    }
}