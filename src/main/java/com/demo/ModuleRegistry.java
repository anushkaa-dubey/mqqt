package com.demo;

import java.util.Collection;
import java.util.concurrent.ConcurrentHashMap;

public class ModuleRegistry {

    // Store active modules
    private final ConcurrentHashMap<String, Module> activeModules = new ConcurrentHashMap<>();

    // new module or updatee
    public void updateModule(String moduleId, int siteId) {

        activeModules.compute(moduleId, (key, module) -> {

            // create
            if (module == null) {
                System.out.println("New Module Connected : " + moduleId);
                return new Module(moduleId, siteId);
            }

            // already exists
            module.updateLastSeen();
            System.out.println("Heartbeat Received : " + moduleId);

            return module;
        });
    }

    // all active modules
    public Collection<Module> getActiveModules() {
        return activeModules.values();
    }

    // Prints all active modules
    public void printModules() {

        System.out.println("\n------ Active Modules ------");

        activeModules.values().forEach(System.out::println);

        System.out.println("----------------------------");
    }

}