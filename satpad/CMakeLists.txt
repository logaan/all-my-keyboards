if(CONFIG_SHIELD_SATPAD AND CONFIG_SSD1306)
  target_sources(app PRIVATE src/display.c)
endif()
