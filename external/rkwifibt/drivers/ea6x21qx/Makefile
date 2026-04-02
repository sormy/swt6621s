SKW_SRC_ROOT := $(shell pwd)

ARCH ?= arm64
KERNEL_SRC ?= $(SKW_SRC_ROOT)/../../../../kernel/
CROSS_COMPILE ?= $(SKW_SRC_ROOT)/../../../../prebuilts/gcc/linux-x86/aarch64/gcc-arm-10.3-2021.07-x86_64-aarch64-none-linux-gnu/bin/aarch64-none-linux-gnu-

.PHONY: skw_bsp skw_wifi skw_bt

skw_extra_symbols := $(SKW_SRC_ROOT)/drivers/seekwaveplatform_lite/Module.symvers
skw_extra_flags := -I$(SKW_SRC_ROOT)/include/linux/platform_data

skw_extra_flags += -DCONFIG_SWT6621S_REGD_SELF_MANAGED
skw_extra_flags += -DCONFIG_SWT6621S_LOG_DEBUG

export skw_extra_flags
export skw_extra_symbols

all: skw_bsp skw_wifi skw_bt
	echo "build swt6652 done"
	echo $(SKW_SRC_ROOT)

skw_wifi: #skw_bsp
	$(MAKE) ARCH=$(ARCH) CROSS_COMPILE=$(CROSS_COMPILE) -C $(KERNEL_SRC) M=$(SKW_SRC_ROOT)/drivers/swt6621s_wifi modules CONFIG_WLAN_VENDOR_SWT6621S=m CONFIG_SWT6621S_NOT_WAKEUP_HOST=y

skw_bt: skw_bsp
	$(MAKE) CONFIG_SEEKWAVE_BSP_DRIVERS="m" CONFIG_SKW_BT="m"  CONFIG_SEEKWAVE_BSP_DRIVERS_V20="y" ARCH=$(ARCH) CROSS_COMPILE=$(CROSS_COMPILE) -C $(KERNEL_SRC) $ M=$(SKW_SRC_ROOT)/drivers/swtbt4l modules

skw_bsp:
	$(MAKE) CONFIG_SEEKWAVE_BSP_DRIVERS="m"  CONFIG_SKW_BT="m" CONFIG_SKW_BSP_UCOM="m" CONFIG_SKW_SDIOHAL="m" ARCH=$(ARCH) CROSS_COMPILE=$(CROSS_COMPILE) -C $(KERNEL_SRC) $ M=$(SKW_SRC_ROOT)/drivers/seekwaveplatform_lite modules


clean:
	$(MAKE) ARCH=$(ARCH) CROSS_COMPILE=$(CROSS_COMPILE) -C $(KERNEL_SRC) M=$(SKW_SRC_ROOT)/drivers/swt6621s_wifi clean

modules_install:
	$(MAKE) INSTALL_MOD_STRIP=1 -C $(KERNEL_SRC) M=$(M)/drivers/seekwaveplatform_v20 modules_install
	$(MAKE) INSTALL_MOD_STRIP=1 -C $(KERNEL_SRC) M=$(M)/drivers/swt6621s_wifi modules_install
	mkdir -p $(OUT_DIR)/../vendor_lib/modules/
	find $(OUT_DIR)/$(M)/ -name "*.ko" -exec cp {} $(OUT_DIR)/../vendor_lib/modules/ \;
