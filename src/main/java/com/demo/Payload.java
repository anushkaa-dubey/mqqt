package com.demo;

public class Payload {
    private String moduleId;
    public Payload() {}

    public Payload(String moduleId) {
        this.moduleId = moduleId;
    }
    public String getModuleId() {
        return moduleId;
    }
    public void setModuleId(String moduleId) {
        this.moduleId = moduleId;
    }
}