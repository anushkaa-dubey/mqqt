package com.demo;

public class Module {

    private String moduleId;
    private int siteId;
    private long lastSeen;

    public Module(String moduleId, int siteId) {
        this.moduleId = moduleId;
        this.siteId = siteId;
        this.lastSeen = System.currentTimeMillis();
    }

    public String getModuleId() {
        return moduleId;
    }

    public int getSiteId() {
        return siteId;
    }

    public long getLastSeen() {
        return lastSeen;
    }

    public void updateLastSeen() {
        this.lastSeen = System.currentTimeMillis();
    }

    @Override
    public String toString() {
        return "Module{" +
                "moduleId='" + moduleId + '\'' +
                ", siteId=" + siteId +
                ", lastSeen=" + lastSeen +
                '}';
    }
}