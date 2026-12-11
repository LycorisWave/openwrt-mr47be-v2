include $(TOPDIR)/rules.mk

LUCI_TITLE:=LuCI support for Wi-Fi 7 Multi-Link Operation (MLO)
LUCI_DESCRIPTION:=Create, configure and monitor 802.11be MLO access points \
	(AP MLD) spanning several radios of one multi-radio wiphy. Adds a \
	"Multi-Link (MLO)" tab to Network > Wireless.
LUCI_DEPENDS:=+luci-base +ucode-mod-nl80211

PKG_LICENSE:=PolyForm-Noncommercial-1.0.0

include $(TOPDIR)/feeds/luci/luci.mk
