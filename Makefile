obj-m += bitland-mifs-wmi.o
KERNELRELEASE ?= $(shell uname -r)
KDIR := /usr/lib/modules/$(KERNELRELEASE)/build

.PHONY: all clean
all:
	$(MAKE) -C $(KDIR) M=$(CURDIR) W=1 modules

clean:
	$(MAKE) -C $(KDIR) M=$(CURDIR) clean
