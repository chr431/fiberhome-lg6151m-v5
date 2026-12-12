include $(TOPDIR)/rules.mk

PKG_NAME:=lg6151m-hw
PKG_VERSION:=1.0.0
PKG_RELEASE:=1

include $(INCLUDE_DIR)/package.mk

LG_REPO_ROOT ?= $(TOPDIR)/../../fiberhome-lg6151m-v5-public

define Package/lg6151m-hw
  SECTION:=utils
  CATEGORY:=Utilities
  TITLE:=LG6151M hardware daemons (fan, hwmon, keyd, signal LEDs)
  DEPENDS:=@(TARGET_mediatek_mt6990)
endef

LG_HW_COMMON_SRCS := \
	$(LG_REPO_ROOT)/src/common/lg_util.c \
	$(LG_REPO_ROOT)/src/common/lg_json.c \
	$(LG_REPO_ROOT)/src/common/lg_sink_v6.c

LG_HW_INC := \
	-I$(LG_REPO_ROOT)/src/common \
	-I$(LG_REPO_ROOT)/src/lg6151m-fan \
	-I$(LG_REPO_ROOT)/src/lg6151m-hwmon \
	-I$(LG_REPO_ROOT)/src/lg6151m-keyd \
	-I$(LG_REPO_ROOT)/src/lg6151m-pmic

LG_HW_CFLAGS := -std=c11 -Os -ffunction-sections -fdata-sections -Wall -Wextra -Werror -DLG_SINK_V6

define Build/Compile
	mkdir -p $(PKG_BUILD_DIR)
	$(TARGET_CC) $(LG_HW_CFLAGS) $(LG_HW_INC) -Wl,--gc-sections \
		-o $(PKG_BUILD_DIR)/lg6151m-fan $(LG_HW_COMMON_SRCS) \
		$(LG_REPO_ROOT)/src/lg6151m-fan/fan_core.c $(LG_REPO_ROOT)/src/lg6151m-fan/lg6151m-fan.c
	$(TARGET_CC) $(LG_HW_CFLAGS) $(LG_HW_INC) -Wl,--gc-sections \
		-o $(PKG_BUILD_DIR)/lg6151m-hwmon $(LG_HW_COMMON_SRCS) \
		$(LG_REPO_ROOT)/src/lg6151m-hwmon/hwmon_core.c $(LG_REPO_ROOT)/src/lg6151m-hwmon/lg6151m-hwmon.c
	$(TARGET_CC) $(LG_HW_CFLAGS) $(LG_HW_INC) -Wl,--gc-sections \
		-o $(PKG_BUILD_DIR)/lg6151m-keyd $(LG_HW_COMMON_SRCS) \
		$(LG_REPO_ROOT)/src/lg6151m-keyd/key_core.c $(LG_REPO_ROOT)/src/lg6151m-keyd/lg6151m-keyd.c
endef

define Package/lg6151m-hw/install
	$(INSTALL_DIR) $(1)/usr/sbin
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/lg6151m-fan $(1)/usr/sbin/lg6151m-fan
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/lg6151m-hwmon $(1)/usr/sbin/lg6151m-hwmon
	$(INSTALL_BIN) $(PKG_BUILD_DIR)/lg6151m-keyd $(1)/usr/sbin/lg6151m-keyd
	$(INSTALL_BIN) ./files/lg6151m-led $(1)/usr/sbin/lg6151m-led
	$(INSTALL_DIR) $(1)/etc/init.d
	$(INSTALL_BIN) ./files/lg6151m_fan.init $(1)/etc/init.d/lg6151m_fan
	$(INSTALL_BIN) ./files/lg6151m_hwmon.init $(1)/etc/init.d/lg6151m_hwmon
	$(INSTALL_BIN) ./files/lg6151m_keyd.init $(1)/etc/init.d/lg6151m_keyd
	$(INSTALL_BIN) ./files/lg6151m_led.init $(1)/etc/init.d/lg6151m_led
endef

$(eval $(call BuildPackage,lg6151m-hw))
