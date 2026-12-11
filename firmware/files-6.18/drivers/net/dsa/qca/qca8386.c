#include <linux/module.h>
#include <linux/phy.h>
#include <linux/netdevice.h>
#include <linux/bitfield.h>
#include <linux/regmap.h>
#include <net/dsa.h>
#include <linux/of.h>
#include <linux/of_net.h>
#include <linux/of_mdio.h>
#include <linux/of_platform.h>
#include <linux/mdio.h>
#include <linux/phylink.h>
#include <linux/gpio/consumer.h>
#include <linux/clk.h>
#include <linux/reset.h>
#include <linux/delay.h>
#include <linux/if_bridge.h>
#include <linux/if_vlan.h>
#include <linux/debugfs.h>
#include <linux/uaccess.h>
#include <linux/dsa/tag_qca.h>

#define QCA8386_ID				0x17

#define QCA8386_HDR_LEN				2

#define QCA8386_MDIO_PAGE_REG			0x0c

#define QCA8386_NUM_PORTS			5
#define QCA8386_CPU_PORT			0

#define QCA8386_REG_MASK_CTRL			0x000
#define   QCA8386_MASK_CTRL_REV_ID_MASK		GENMASK(7, 0)
#define   QCA8386_MASK_CTRL_REV_ID(x)		FIELD_GET(QCA8386_MASK_CTRL_REV_ID_MASK, x)
#define   QCA8386_MASK_CTRL_DEVICE_ID_MASK	GENMASK(15, 8)
#define   QCA8386_MASK_CTRL_DEVICE_ID(x)	FIELD_GET(QCA8386_MASK_CTRL_DEVICE_ID_MASK, x)

#define QCA8386_REG_PORT_STATUS(_i)		(0x07c + (_i) * 4)
#define   QCA8386_PORT_STATUS_SPEED		GENMASK(1, 0)
#define   QCA8386_PORT_STATUS_SPEED_10		0
#define   QCA8386_PORT_STATUS_SPEED_100		0x1
#define   QCA8386_PORT_STATUS_SPEED_1000	0x2

#define   QCA8386_PORT_STATUS_SPEED_2500	QCA8386_PORT_STATUS_SPEED_1000
#define   QCA8386_PORT_STATUS_TXMAC		BIT(2)
#define   QCA8386_PORT_STATUS_RXMAC		BIT(3)
#define   QCA8386_PORT_STATUS_TXFLOW		BIT(4)
#define   QCA8386_PORT_STATUS_RXFLOW		BIT(5)
#define   QCA8386_PORT_STATUS_DUPLEX		BIT(6)
#define   QCA8386_PORT_STATUS_LINK_AUTO		BIT(9)

#define QCA8386_REG_PORT_HDR_CTRL(_i)		(0x9c + (_i) * 4)
#define   QCA8386_PORT_HDR_CTRL_RX_MASK		GENMASK(3, 2)
#define   QCA8386_PORT_HDR_CTRL_TX_MASK		GENMASK(1, 0)
#define   QCA8386_PORT_HDR_CTRL_ALL		2

#define QCA8386_REG_GLOBAL_FW_CTRL0		0x620
#define   QCA8386_GLOBAL_FW_CTRL0_CPU_PORT_EN	BIT(10)

#define QCA8386_REG_GLOBAL_FW_CTRL1		0x624
#define   QCA8386_FW_CTRL1_IGMP_DP_MASK		GENMASK(30, 24)
#define   QCA8386_FW_CTRL1_BC_DP_MASK		GENMASK(22, 16)
#define   QCA8386_FW_CTRL1_MC_DP_MASK		GENMASK(14, 8)
#define   QCA8386_FW_CTRL1_UC_DP_MASK		GENMASK(6, 0)

#define QCA8386_PORT_LOOKUP_CTRL(_i)		(0x660 + (_i) * 0xc)
#define   QCA8386_PORT_LOOKUP_MEMBER		GENMASK(6, 0)
#define   QCA8386_PORT_LOOKUP_VLAN_MODE_MASK	GENMASK(9, 8)
#define   QCA8386_PORT_LOOKUP_VLAN_MODE(x)	FIELD_PREP(QCA8386_PORT_LOOKUP_VLAN_MODE_MASK, x)
#define   QCA8386_PORT_LOOKUP_VLAN_MODE_NONE	QCA8386_PORT_LOOKUP_VLAN_MODE(0x0)
#define   QCA8386_PORT_LOOKUP_VLAN_MODE_SECURE	QCA8386_PORT_LOOKUP_VLAN_MODE(0x3)
#define   QCA8386_PORT_LOOKUP_STATE_MASK	GENMASK(18, 16)
#define   QCA8386_PORT_LOOKUP_STATE(x)		FIELD_PREP(QCA8386_PORT_LOOKUP_STATE_MASK, x)
#define   QCA8386_PORT_LOOKUP_STATE_DISABLED	QCA8386_PORT_LOOKUP_STATE(0x0)
#define   QCA8386_PORT_LOOKUP_STATE_BLOCKING	QCA8386_PORT_LOOKUP_STATE(0x1)
#define   QCA8386_PORT_LOOKUP_STATE_LISTENING	QCA8386_PORT_LOOKUP_STATE(0x2)
#define   QCA8386_PORT_LOOKUP_STATE_LEARNING	QCA8386_PORT_LOOKUP_STATE(0x3)
#define   QCA8386_PORT_LOOKUP_STATE_FORWARD	QCA8386_PORT_LOOKUP_STATE(0x4)
#define   QCA8386_PORT_LOOKUP_LEARN		BIT(20)

#define QCA8386_REG_VTU_FUNC0			0x610
#define   QCA8386_VTU_FUNC0_VALID		BIT(20)
#define   QCA8386_VTU_FUNC0_IVL_EN		BIT(19)
#define   QCA8386_VTU_FUNC0_EG_MODE_PORT_SHIFT(_i)	(4 + (_i) * 2)
#define   QCA8386_VTU_FUNC0_EG_MODE_MASK	GENMASK(1, 0)
#define   QCA8386_VTU_FUNC0_EG_MODE_PORT_MASK(_i)	(GENMASK(1, 0) << QCA8386_VTU_FUNC0_EG_MODE_PORT_SHIFT(_i))
#define   QCA8386_VTU_FUNC0_EG_MODE_UNTAG	FIELD_PREP(QCA8386_VTU_FUNC0_EG_MODE_MASK, 0x1)
#define   QCA8386_VTU_FUNC0_EG_MODE_PORT_UNTAG(_i)	(QCA8386_VTU_FUNC0_EG_MODE_UNTAG << QCA8386_VTU_FUNC0_EG_MODE_PORT_SHIFT(_i))
#define   QCA8386_VTU_FUNC0_EG_MODE_TAG		FIELD_PREP(QCA8386_VTU_FUNC0_EG_MODE_MASK, 0x2)
#define   QCA8386_VTU_FUNC0_EG_MODE_PORT_TAG(_i)	(QCA8386_VTU_FUNC0_EG_MODE_TAG << QCA8386_VTU_FUNC0_EG_MODE_PORT_SHIFT(_i))
#define   QCA8386_VTU_FUNC0_EG_MODE_NOT		FIELD_PREP(QCA8386_VTU_FUNC0_EG_MODE_MASK, 0x3)
#define   QCA8386_VTU_FUNC0_EG_MODE_PORT_NOT(_i)	(QCA8386_VTU_FUNC0_EG_MODE_NOT << QCA8386_VTU_FUNC0_EG_MODE_PORT_SHIFT(_i))
#define QCA8386_REG_VTU_FUNC1			0x614
#define   QCA8386_VTU_FUNC1_BUSY		BIT(31)
#define   QCA8386_VTU_FUNC1_VID_MASK		GENMASK(27, 16)
#define   QCA8386_VTU_FUNC1_FULL		BIT(4)

enum qca8386_vlan_cmd {
	QCA8386_VLAN_FLUSH = 1,
	QCA8386_VLAN_LOAD = 2,
	QCA8386_VLAN_PURGE = 3,
	QCA8386_VLAN_READ = 6,
};

#define QCA8386_PORT_VID_DEF			1
#define QCA8386_CPU_VID_BASE			4080
#define QCA8386_REG_PORT_VLAN_CTRL0(_i)		(0x420 + (_i) * 8)
#define   QCA8386_PORT_VLAN_CVID(x)		FIELD_PREP(GENMASK(27, 16), x)
#define   QCA8386_PORT_VLAN_SVID(x)		FIELD_PREP(GENMASK(11, 0), x)
#define QCA8386_REG_PORT_VLAN_CTRL1(_i)		(0x424 + (_i) * 8)
#define   QCA8386_PORT_VLAN_EG_MODE_MASK	GENMASK(13, 12)
#define   QCA8386_PORT_VLAN_EG_MODE_UNMOD	0
#define   QCA8386_PORT_VLAN_EG_MODE_TAGGED	2
#define QCA8386_EGRESS_VLAN(x)			(0x0c70 + (4 * ((x) / 2)))
#define   QCA8386_EGREES_VLAN_PORT_SHIFT(_i)	(16 * ((_i) % 2))
#define   QCA8386_EGREES_VLAN_PORT_MASK(_i)	(GENMASK(11, 0) << QCA8386_EGREES_VLAN_PORT_SHIFT(_i))
#define   QCA8386_EGREES_VLAN_PORT(_i, x)	((x) << QCA8386_EGREES_VLAN_PORT_SHIFT(_i))

static bool rx_vlan_rss;
module_param(rx_vlan_rss, bool, 0444);
MODULE_PARM_DESC(rx_vlan_rss,
		 "Tag CPU RX frames with per-port VID 4081-4084 for PPE RSS (disables 802.1Q VLAN)");

#define QCA8386_WORK_MODE_CFG			0x90f030
#define   QCA8386_WORK_MODE_MASK		GENMASK(5, 0)
#define   QCA8386_WORK_MODE_SWITCH		BIT(4)

#define QCA8386_CLK_REG_BASE			0x800000
#define QCA8386_CLK_MAC_STRIDE			0x40
#define QCA8386_CLK_MAC0_TX			(QCA8386_CLK_REG_BASE + 0x014)
#define QCA8386_CLK_MAC_TX(_p)			(QCA8386_CLK_MAC0_TX + (_p) * QCA8386_CLK_MAC_STRIDE)
#define QCA8386_CLK_MAC_RX(_p)			(QCA8386_CLK_MAC_TX(_p) + 0x20)
#define   QCA8386_CLK_BRANCH_EN			BIT(0)

#define QCA8386_CLK_PORT_BASE(_p)		(QCA8386_CLK_REG_BASE + (_p) * QCA8386_CLK_MAC_STRIDE)
#define QCA8386_CLK_DIR_TX			0x00
#define QCA8386_CLK_DIR_RX			0x20
#define   QCA8386_CLK_CMD			0x00
#define     QCA8386_CLK_CMD_UPDATE		BIT(0)
#define   QCA8386_CLK_CFG			0x04
#define   QCA8386_CLK_M				0x08
#define   QCA8386_CLK_N				0x0c
#define   QCA8386_CLK_D				0x10
#define   QCA8386_CLK_BRANCH0			0x14
#define   QCA8386_CLK_BRANCH1			0x18

#define QCA8386_CLK_CFG_2500M			0x600
#define QCA8386_CLK_CFG_1000M			0x604
#define QCA8386_CLK_CFG_100M			0x618
#define QCA8386_CLK_N_DEFAULT			0x3
#define QCA8386_CLK_D_DEFAULT			0x80000000

#define QCA8386_REG_HEADER_CTRL			0x098

#define QCA8386_REG_ATU_FUNC			0x60c
#define   QCA8386_ATU_FUNC_BUSY			BIT(31)
#define   QCA8386_ATU_FUNC_REQ			BIT(30)
#define   QCA8386_FDB_FLUSH			1

#define QCA8386_MAX_FRAME_SIZE			0x78

#define QCA8386_MAX_REGISTER			0x16ac

struct qca8386_info {
	u8 id;
	const char *name;
};

#define QCA8386_NUM_RESETS	13

static const char * const qca8386_reset_names[QCA8386_NUM_RESETS] = {
	"switch_core",
	"mac0_tx", "mac0_rx",
	"mac1_tx", "mac1_rx",
	"mac2_tx", "mac2_rx",
	"mac3_tx", "mac3_rx",
	"mac4_tx", "mac4_rx",
	"mac5_tx", "mac5_rx",
};

#define QCA8386_CLKS_PER_PORT	4
#define QCA8386_NUM_CLKS	(QCA8386_NUM_PORTS * QCA8386_CLKS_PER_PORT)

static const char * const qca8386_clk_names[QCA8386_NUM_CLKS] = {
	"mac0_tx", "mac0_rx", "mac0_tx_srds1", "mac0_rx_srds1",
	"mac1_tx", "mac1_rx", "mac1_gephy_tx", "mac1_gephy_rx",
	"mac2_tx", "mac2_rx", "mac2_gephy_tx", "mac2_gephy_rx",
	"mac3_tx", "mac3_rx", "mac3_gephy_tx", "mac3_gephy_rx",
	"mac4_tx", "mac4_rx", "mac4_gephy_tx", "mac4_gephy_rx",
};

#define QCA8386_CLK_RATE_2500M	312500000UL
#define QCA8386_CLK_RATE_1000M	125000000UL
#define QCA8386_CLK_RATE_100M	25000000UL
#define QCA8386_CLK_RATE_10M	2500000UL

struct qca8386_priv {
	struct device *dev;
	struct mii_bus *bus;
	struct regmap *regmap;
	struct dsa_switch *ds;
	const struct qca8386_info *info;

	struct reset_control_bulk_data resets[QCA8386_NUM_RESETS];
	struct clk_bulk_data clks[QCA8386_NUM_CLKS];

	struct mutex reg_mutex;
	struct dentry *debugfs;
	u32 dbg_reg;
	u8 switch_id;
	u8 switch_revision;
};

#define QCA8386_MII_REG_UPPER_16	BIT(1)

static void
qca8386_split_addr(u32 regaddr, u16 *r1, u16 *r2, u16 *page)
{
	*r1 = regaddr & 0x1f;
	*r2 = (regaddr >> 5) & 0x7;
	*page = (regaddr >> 8) & 0xffff;
}

static int
qca8386_mii_write_lo(struct mii_bus *bus, int phy_id, u32 regnum, u32 val)
{
	int ret;
	u16 lo;

	lo = val & 0xffff;
	ret = bus->write(bus, phy_id, regnum, lo);
	if (ret < 0)
		dev_err_ratelimited(&bus->dev,
				    "failed to write qca8386 32bit lo register\n");

	return ret;
}

static int
qca8386_mii_write_hi(struct mii_bus *bus, int phy_id, u32 regnum, u32 val)
{
	int ret;
	u16 hi;

	hi = (u16)(val >> 16);
	ret = bus->write(bus, phy_id, regnum, hi);
	if (ret < 0)
		dev_err_ratelimited(&bus->dev,
				    "failed to write qca8386 32bit hi register\n");

	return ret;
}

static int
qca8386_mii_read_lo(struct mii_bus *bus, int phy_id, u32 regnum, u32 *val)
{
	int ret;

	ret = bus->read(bus, phy_id, regnum);
	if (ret < 0)
		goto err;

	*val = ret & 0xffff;
	return 0;

err:
	dev_err_ratelimited(&bus->dev,
			    "failed to read qca8386 32bit lo register\n");
	*val = 0;

	return ret;
}

static int
qca8386_mii_read_hi(struct mii_bus *bus, int phy_id, u32 regnum, u32 *val)
{
	int ret;

	ret = bus->read(bus, phy_id, regnum);
	if (ret < 0)
		goto err;

	*val = ret << 16;
	return 0;

err:
	dev_err_ratelimited(&bus->dev,
			    "failed to read qca8386 32bit hi register\n");
	*val = 0;

	return ret;
}

static int
qca8386_mii_read32(struct mii_bus *bus, int phy_id, u32 regnum, u32 *val)
{
	u32 hi, lo;
	int ret;

	*val = 0;

	ret = qca8386_mii_read_lo(bus, phy_id, regnum, &lo);
	if (ret < 0)
		goto err;

	ret = qca8386_mii_read_hi(bus, phy_id,
				  regnum | QCA8386_MII_REG_UPPER_16, &hi);
	if (ret < 0)
		goto err;

	*val = lo | hi;

err:
	return ret;
}

static void
qca8386_mii_write32(struct mii_bus *bus, int phy_id, u32 regnum, u32 val)
{
	if (qca8386_mii_write_lo(bus, phy_id, regnum, val) < 0)
		return;

	qca8386_mii_write_hi(bus, phy_id,
			     regnum | QCA8386_MII_REG_UPPER_16, val);
}

static int
qca8386_set_page(struct qca8386_priv *priv, u16 page)
{
	struct mii_bus *bus = priv->bus;
	int ret;

	ret = bus->write(bus, 0x18, QCA8386_MDIO_PAGE_REG, page);
	if (ret < 0) {
		dev_err_ratelimited(&bus->dev,
				    "failed to set qca8386 page\n");
		return ret;
	}

	usleep_range(1000, 2000);
	return 0;
}

static int
qca8386_read_mii(struct qca8386_priv *priv, u32 reg, u32 *val)
{
	struct mii_bus *bus = priv->bus;
	u16 r1, r2, page;
	int ret;

	qca8386_split_addr(reg, &r1, &r2, &page);

	mutex_lock_nested(&bus->mdio_lock, MDIO_MUTEX_NESTED);

	ret = qca8386_set_page(priv, page);
	if (ret < 0)
		goto exit;

	ret = qca8386_mii_read32(bus, 0x10 | r2, r1, val);

exit:
	mutex_unlock(&bus->mdio_lock);
	return ret;
}

static int
qca8386_write_mii(struct qca8386_priv *priv, u32 reg, u32 val)
{
	struct mii_bus *bus = priv->bus;
	u16 r1, r2, page;
	int ret;

	qca8386_split_addr(reg, &r1, &r2, &page);

	mutex_lock_nested(&bus->mdio_lock, MDIO_MUTEX_NESTED);

	ret = qca8386_set_page(priv, page);
	if (ret < 0)
		goto exit;

	qca8386_mii_write32(bus, 0x10 | r2, r1, val);

exit:
	mutex_unlock(&bus->mdio_lock);
	return ret;
}

static int
qca8386_regmap_update_bits_mii(struct qca8386_priv *priv, u32 reg,
			       u32 mask, u32 write_val)
{
	struct mii_bus *bus = priv->bus;
	u16 r1, r2, page;
	u32 val;
	int ret;

	qca8386_split_addr(reg, &r1, &r2, &page);

	mutex_lock_nested(&bus->mdio_lock, MDIO_MUTEX_NESTED);

	ret = qca8386_set_page(priv, page);
	if (ret < 0)
		goto exit;

	ret = qca8386_mii_read32(bus, 0x10 | r2, r1, &val);
	if (ret < 0)
		goto exit;

	val &= ~mask;
	val |= write_val;
	qca8386_mii_write32(bus, 0x10 | r2, r1, val);

exit:
	mutex_unlock(&bus->mdio_lock);

	return ret;
}

static int
qca8386_bulk_read(void *ctx, const void *reg_buf, size_t reg_len,
		  void *val_buf, size_t val_len)
{
	int i, count = val_len / sizeof(u32), ret;
	struct qca8386_priv *priv = ctx;
	u32 reg = *(u16 *)reg_buf;

	for (i = 0; i < count; i++, reg += sizeof(u32)) {
		ret = qca8386_read_mii(priv, reg, val_buf + i);
		if (ret < 0)
			return ret;
	}

	return 0;
}

static int
qca8386_bulk_gather_write(void *ctx, const void *reg_buf, size_t reg_len,
			  const void *val_buf, size_t val_len)
{
	int i, count = val_len / sizeof(u32), ret;
	struct qca8386_priv *priv = ctx;
	u32 reg = *(u16 *)reg_buf;
	u32 *val = (u32 *)val_buf;

	for (i = 0; i < count; i++, reg += sizeof(u32), val++) {
		ret = qca8386_write_mii(priv, reg, *val);
		if (ret < 0)
			return ret;
	}

	return 0;
}

static int
qca8386_bulk_write(void *ctx, const void *data, size_t bytes)
{
	return qca8386_bulk_gather_write(ctx, data, sizeof(u16),
					data + sizeof(u16), bytes - sizeof(u16));
}

static int
qca8386_regmap_update_bits(void *ctx, u32 reg, u32 mask, u32 write_val)
{
	struct qca8386_priv *priv = ctx;

	return qca8386_regmap_update_bits_mii(priv, reg, mask, write_val);
}

static const struct regmap_config qca8386_regmap_config = {
	.reg_bits = 16,
	.val_bits = 32,
	.reg_stride = 4,
	.max_register = QCA8386_MAX_REGISTER,
	.read = qca8386_bulk_read,
	.write = qca8386_bulk_write,
	.reg_update_bits = qca8386_regmap_update_bits,
	.disable_locking = true,
	.cache_type = REGCACHE_NONE,
	.max_raw_read = 32,

	.use_single_write = true,
};

static int qca8386_read(struct qca8386_priv *priv, u32 reg, u32 *val)
{
	return regmap_read(priv->regmap, reg, val);
}

static int qca8386_write(struct qca8386_priv *priv, u32 reg, u32 val)
{
	return regmap_write(priv->regmap, reg, val);
}

static int qca8386_rmw(struct qca8386_priv *priv, u32 reg, u32 mask, u32 write_val)
{
	return regmap_update_bits(priv->regmap, reg, mask, write_val);
}

static int qca8386_fdb_flush(struct qca8386_priv *priv)
{
	u32 val;
	int ret;

	ret = qca8386_write(priv, QCA8386_REG_ATU_FUNC,
			    QCA8386_ATU_FUNC_REQ | QCA8386_FDB_FLUSH);
	if (ret)
		return ret;

	return regmap_read_poll_timeout(priv->regmap, QCA8386_REG_ATU_FUNC, val,
					!(val & QCA8386_ATU_FUNC_BUSY),
					1000, 100000);
}

static int qca8386_read_switch_id(struct qca8386_priv *priv)
{
	u32 val;
	u8 id;
	int ret;

	if (!priv->info)
		return -ENODEV;

	ret = qca8386_read(priv, QCA8386_REG_MASK_CTRL, &val);
	if (ret < 0)
		return -ENODEV;

	id = QCA8386_MASK_CTRL_DEVICE_ID(val);
	if (id != priv->info->id) {
		dev_err(priv->dev,
			"Switch id detected %x but expected %x\n",
			id, priv->info->id);
		return -ENODEV;
	}

	priv->switch_id = id;
	priv->switch_revision = QCA8386_MASK_CTRL_REV_ID(val);

	dev_info(priv->dev, "%s: detected QCA8386 (id 0x%02x rev 0x%02x)\n",
		 priv->info->name, priv->switch_id, priv->switch_revision);

	return 0;
}

static void qca8386_clk_gen_set(struct qca8386_priv *priv, u32 base, u32 cfg)
{
	qca8386_write_mii(priv, base + QCA8386_CLK_CFG, cfg);
	qca8386_write_mii(priv, base + QCA8386_CLK_M, 0);
	qca8386_write_mii(priv, base + QCA8386_CLK_N, QCA8386_CLK_N_DEFAULT);
	qca8386_write_mii(priv, base + QCA8386_CLK_D, QCA8386_CLK_D_DEFAULT);

	qca8386_write_mii(priv, base + QCA8386_CLK_CMD, QCA8386_CLK_CMD_UPDATE);

	qca8386_write_mii(priv, base + QCA8386_CLK_BRANCH0, QCA8386_CLK_BRANCH_EN);
	qca8386_write_mii(priv, base + QCA8386_CLK_BRANCH1, QCA8386_CLK_BRANCH_EN);
}

static void qca8386_port_clk_rate_set(struct qca8386_priv *priv, int port,
				      int speed)
{
	u32 base = QCA8386_CLK_PORT_BASE(port);
	u32 cfg;

	switch (speed) {
	case SPEED_2500:
		cfg = QCA8386_CLK_CFG_2500M;
		break;
	case SPEED_1000:
		cfg = QCA8386_CLK_CFG_1000M;
		break;
	case SPEED_100:
	case SPEED_10:

		cfg = QCA8386_CLK_CFG_100M;
		break;
	default:
		return;
	}

	qca8386_clk_gen_set(priv, base + QCA8386_CLK_DIR_TX, cfg);
	qca8386_clk_gen_set(priv, base + QCA8386_CLK_DIR_RX, cfg);
}

static void qca8386_port_set_status(struct qca8386_priv *priv, int port, int enable)
{
	u32 mask = QCA8386_PORT_STATUS_TXMAC | QCA8386_PORT_STATUS_RXMAC;

	if (enable)
		qca8386_rmw(priv, QCA8386_REG_PORT_STATUS(port), 0, mask);
	else
		qca8386_rmw(priv, QCA8386_REG_PORT_STATUS(port), mask, 0);
}

static ssize_t qca8386_dbg_reg_write(struct file *file, const char __user *ubuf,
				     size_t len, loff_t *ppos)
{
	struct qca8386_priv *priv = file->private_data;
	char buf[32];
	u32 addr, val;
	int n;

	if (len >= sizeof(buf))
		return -EINVAL;
	if (copy_from_user(buf, ubuf, len))
		return -EFAULT;
	buf[len] = '\0';

	n = sscanf(buf, "%i %i", &addr, &val);
	if (n < 1)
		return -EINVAL;

	if (n == 2) {
		int ret = qca8386_write_mii(priv, addr, val);

		if (ret)
			return ret;
	}
	priv->dbg_reg = addr;

	return len;
}

static ssize_t qca8386_dbg_reg_read(struct file *file, char __user *ubuf,
				    size_t len, loff_t *ppos)
{
	struct qca8386_priv *priv = file->private_data;
	char buf[64];
	u32 val = 0;
	int ret, n;

	ret = qca8386_read_mii(priv, priv->dbg_reg, &val);
	if (ret)
		return ret;

	n = scnprintf(buf, sizeof(buf), "0x%08x = 0x%08x\n", priv->dbg_reg, val);

	return simple_read_from_buffer(ubuf, len, ppos, buf, n);
}

static const struct file_operations qca8386_dbg_reg_fops = {
	.owner	= THIS_MODULE,
	.open	= simple_open,
	.read	= qca8386_dbg_reg_read,
	.write	= qca8386_dbg_reg_write,
	.llseek	= default_llseek,
};

static void qca8386_debugfs_init(struct qca8386_priv *priv)
{

	priv->debugfs = debugfs_create_dir(dev_name(priv->dev), NULL);
	debugfs_create_file("reg", 0600, priv->debugfs, priv,
			    &qca8386_dbg_reg_fops);
}

static enum dsa_tag_protocol
qca8386_get_tag_protocol(struct dsa_switch *ds, int port,
			 enum dsa_tag_protocol mp)
{
	return DSA_TAG_PROTO_QCA;
}

static int qca8386_connect_tag_protocol(struct dsa_switch *ds,
					enum dsa_tag_protocol proto)
{
	struct qca_tagger_data *tagger_data;

	if (proto != DSA_TAG_PROTO_QCA)
		return -EOPNOTSUPP;

	tagger_data = ds->tagger_data;
	tagger_data->rx_vlan_base = rx_vlan_rss ? QCA8386_CPU_VID_BASE : 0;

	return 0;
}

static int qca8386_setup(struct dsa_switch *ds)
{
	struct qca8386_priv *priv = ds->priv;
	struct dsa_port *dp;
	u32 val;
	int ret;

	ret = reset_control_bulk_reset(QCA8386_NUM_RESETS, priv->resets);
	if (ret) {
		dev_err(priv->dev, "failed to reset switch core: %d\n", ret);
		return ret;
	}

	usleep_range(1000, 2000);

	ret = clk_bulk_prepare_enable(QCA8386_NUM_CLKS, priv->clks);
	if (ret) {
		dev_err(priv->dev, "failed to enable port clocks: %d\n", ret);
		return ret;
	}

	ret = qca8386_read_mii(priv, QCA8386_WORK_MODE_CFG, &val);
	if (ret)
		return ret;

	if ((val & QCA8386_WORK_MODE_MASK) != QCA8386_WORK_MODE_SWITCH) {
		dev_info(priv->dev, "work mode 0x%02x -> switch\n",
			 (u32)(val & QCA8386_WORK_MODE_MASK));

		val &= ~QCA8386_WORK_MODE_MASK;
		val |= QCA8386_WORK_MODE_SWITCH;

		ret = qca8386_write_mii(priv, QCA8386_WORK_MODE_CFG, val);
		if (ret)
			return ret;
	}

	ret = qca8386_rmw(priv, QCA8386_REG_GLOBAL_FW_CTRL0,
			  QCA8386_GLOBAL_FW_CTRL0_CPU_PORT_EN,
			  QCA8386_GLOBAL_FW_CTRL0_CPU_PORT_EN);
	if (ret)
		return ret;

	if (rx_vlan_rss) {
		ret = qca8386_rmw(priv, QCA8386_REG_PORT_HDR_CTRL(QCA8386_CPU_PORT),
				  QCA8386_PORT_HDR_CTRL_RX_MASK | QCA8386_PORT_HDR_CTRL_TX_MASK,
				  FIELD_PREP(QCA8386_PORT_HDR_CTRL_RX_MASK, QCA8386_PORT_HDR_CTRL_ALL));
		if (ret)
			return ret;

		ret = qca8386_rmw(priv, QCA8386_REG_PORT_VLAN_CTRL1(QCA8386_CPU_PORT),
				  QCA8386_PORT_VLAN_EG_MODE_MASK,
				  FIELD_PREP(QCA8386_PORT_VLAN_EG_MODE_MASK,
					     QCA8386_PORT_VLAN_EG_MODE_TAGGED));
		if (ret)
			return ret;
	} else {
		ds->configure_vlan_while_not_filtering = true;

		ret = qca8386_rmw(priv, QCA8386_REG_PORT_HDR_CTRL(QCA8386_CPU_PORT),
				  QCA8386_PORT_HDR_CTRL_RX_MASK | QCA8386_PORT_HDR_CTRL_TX_MASK,
				  FIELD_PREP(QCA8386_PORT_HDR_CTRL_RX_MASK, QCA8386_PORT_HDR_CTRL_ALL) |
				  FIELD_PREP(QCA8386_PORT_HDR_CTRL_TX_MASK, QCA8386_PORT_HDR_CTRL_ALL));
		if (ret)
			return ret;

		ret = qca8386_rmw(priv, QCA8386_REG_PORT_VLAN_CTRL1(QCA8386_CPU_PORT),
				  QCA8386_PORT_VLAN_EG_MODE_MASK,
				  FIELD_PREP(QCA8386_PORT_VLAN_EG_MODE_MASK,
					     QCA8386_PORT_VLAN_EG_MODE_UNMOD));
		if (ret)
			return ret;
	}

	dsa_switch_for_each_port(dp, ds) {
		ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(dp->index),
				  QCA8386_PORT_LOOKUP_MEMBER, 0);
		if (ret)
			return ret;
	}

	dsa_switch_for_each_user_port(dp, ds)
		qca8386_port_set_status(priv, dp->index, 0);

	ret = qca8386_write(priv, QCA8386_REG_GLOBAL_FW_CTRL1,
			    FIELD_PREP(QCA8386_FW_CTRL1_IGMP_DP_MASK, dsa_cpu_ports(ds)) |
			    FIELD_PREP(QCA8386_FW_CTRL1_BC_DP_MASK, dsa_cpu_ports(ds)) |
			    FIELD_PREP(QCA8386_FW_CTRL1_MC_DP_MASK, dsa_cpu_ports(ds)) |
			    FIELD_PREP(QCA8386_FW_CTRL1_UC_DP_MASK, dsa_cpu_ports(ds)));
	if (ret)
		return ret;

	dsa_switch_for_each_user_port(dp, ds) {
		u8 port = dp->index, cpu_port = dp->cpu_dp->index;

		ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(port),
				  QCA8386_PORT_LOOKUP_MEMBER, BIT(cpu_port));
		if (ret)
			return ret;

		ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(cpu_port),
				  BIT(port), BIT(port));
		if (ret)
			return ret;

		ret = qca8386_rmw(priv, QCA8386_EGRESS_VLAN(port),
				  QCA8386_EGREES_VLAN_PORT_MASK(port),
				  QCA8386_EGREES_VLAN_PORT(port, QCA8386_PORT_VID_DEF));
		if (ret)
			return ret;

		ret = qca8386_write(priv, QCA8386_REG_PORT_VLAN_CTRL0(port),
				    QCA8386_PORT_VLAN_CVID(rx_vlan_rss ? (QCA8386_CPU_VID_BASE + port) : QCA8386_PORT_VID_DEF) |
				    QCA8386_PORT_VLAN_SVID(rx_vlan_rss ? (QCA8386_CPU_VID_BASE + port) : QCA8386_PORT_VID_DEF));
		if (ret)
			return ret;

		ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(port),
				  QCA8386_PORT_LOOKUP_VLAN_MODE_MASK,
				  QCA8386_PORT_LOOKUP_VLAN_MODE_NONE);
		if (ret)
			return ret;
	}

	ret = qca8386_write(priv, QCA8386_REG_HEADER_CTRL, 0);
	if (ret)
		return ret;

	ret = qca8386_write(priv, QCA8386_MAX_FRAME_SIZE,
			    ETH_FRAME_LEN + ETH_FCS_LEN + VLAN_HLEN + QCA8386_HDR_LEN);
	if (ret)
		return ret;

	ret = qca8386_fdb_flush(priv);
	if (ret) {
		dev_err(priv->dev, "failed to flush the address table: %d", ret);
		return ret;
	}

	ret = qca8386_write(priv, QCA8386_REG_VTU_FUNC1,
			    QCA8386_VTU_FUNC1_BUSY | QCA8386_VLAN_FLUSH);
	if (ret)
		return ret;

	ret = regmap_read_poll_timeout(priv->regmap, QCA8386_REG_VTU_FUNC1, val,
				       !(val & QCA8386_VTU_FUNC1_BUSY),
				       1000, 100000);
	if (ret)
		return ret;

	ret = qca8386_read(priv, QCA8386_REG_GLOBAL_FW_CTRL0, &val);
	if (ret)
		return ret;

	dev_info(priv->dev,
		 "qca8386 setup complete (CPU port + %d user ports), FW_CTRL0=0x%08x\n",
		 QCA8386_NUM_PORTS - 1, val);

	if (!val)
		dev_warn(priv->dev,
			 "switch core still reads back zero - core may be held in reset\n");

	return 0;
}

static int qca8386_update_port_member(struct qca8386_priv *priv, int port,
				      const struct net_device *bridge_dev,
				      bool join)
{
	struct dsa_port *dp = dsa_to_port(priv->ds, port), *other_dp;
	u32 port_mask = BIT(dp->cpu_dp->index);
	int i, ret;

	for (i = 0; i < QCA8386_NUM_PORTS; i++) {
		if (i == port || dsa_is_cpu_port(priv->ds, i))
			continue;

		other_dp = dsa_to_port(priv->ds, i);
		if (!dsa_port_offloads_bridge_dev(other_dp, bridge_dev))
			continue;

		if (join) {
			port_mask |= BIT(i);
			ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(i),
					  BIT(port), BIT(port));
		} else {
			ret = qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(i),
					  BIT(port), 0);
		}
		if (ret)
			return ret;
	}

	return qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(port),
			   QCA8386_PORT_LOOKUP_MEMBER, port_mask);
}

static int qca8386_port_bridge_join(struct dsa_switch *ds, int port,
				    struct dsa_bridge bridge,
				    bool *tx_fwd_offload,
				    struct netlink_ext_ack *extack)
{
	struct qca8386_priv *priv = ds->priv;

	return qca8386_update_port_member(priv, port, bridge.dev, true);
}

static void qca8386_port_bridge_leave(struct dsa_switch *ds, int port,
				      struct dsa_bridge bridge)
{
	struct qca8386_priv *priv = ds->priv;
	int ret;

	ret = qca8386_update_port_member(priv, port, bridge.dev, false);
	if (ret)
		dev_err(priv->dev,
			"failed to update port member on bridge leave: %d\n",
			ret);
}

static int qca8386_vlan_access(struct qca8386_priv *priv,
			       enum qca8386_vlan_cmd cmd, u16 vid)
{
	u32 reg;
	int ret;

	reg = QCA8386_VTU_FUNC1_BUSY | cmd |
	      FIELD_PREP(QCA8386_VTU_FUNC1_VID_MASK, vid);

	ret = qca8386_write(priv, QCA8386_REG_VTU_FUNC1, reg);
	if (ret)
		return ret;

	ret = regmap_read_poll_timeout(priv->regmap, QCA8386_REG_VTU_FUNC1, reg,
				       !(reg & QCA8386_VTU_FUNC1_BUSY),
				       1000, 100000);
	if (ret)
		return ret;

	if (cmd == QCA8386_VLAN_LOAD && (reg & QCA8386_VTU_FUNC1_FULL))
		return -ENOMEM;

	return 0;
}

static int qca8386_vlan_add(struct qca8386_priv *priv, u8 port, u16 vid,
			    bool untagged)
{
	u32 reg;
	int ret;

	if (vid == 0)
		return 0;

	mutex_lock(&priv->reg_mutex);
	ret = qca8386_vlan_access(priv, QCA8386_VLAN_READ, vid);
	if (ret < 0)
		goto out;

	ret = qca8386_read(priv, QCA8386_REG_VTU_FUNC0, &reg);
	if (ret < 0)
		goto out;

	if (!(reg & QCA8386_VTU_FUNC0_VALID))
		reg = QCA8386_VTU_FUNC0_VALID | QCA8386_VTU_FUNC0_IVL_EN |
		      GENMASK(17, 4);

	reg |= QCA8386_VTU_FUNC0_VALID | QCA8386_VTU_FUNC0_IVL_EN;
	reg &= ~QCA8386_VTU_FUNC0_EG_MODE_PORT_MASK(port);
	if (untagged)
		reg |= QCA8386_VTU_FUNC0_EG_MODE_PORT_UNTAG(port);
	else
		reg |= QCA8386_VTU_FUNC0_EG_MODE_PORT_TAG(port);

	ret = qca8386_write(priv, QCA8386_REG_VTU_FUNC0, reg);
	if (ret)
		goto out;

	ret = qca8386_vlan_access(priv, QCA8386_VLAN_LOAD, vid);

out:
	mutex_unlock(&priv->reg_mutex);
	return ret;
}

static int qca8386_vlan_del(struct qca8386_priv *priv, u8 port, u16 vid)
{
	u32 reg, mask;
	int ret, i;
	bool del;

	mutex_lock(&priv->reg_mutex);
	ret = qca8386_vlan_access(priv, QCA8386_VLAN_READ, vid);
	if (ret < 0)
		goto out;

	ret = qca8386_read(priv, QCA8386_REG_VTU_FUNC0, &reg);
	if (ret < 0)
		goto out;

	reg &= ~QCA8386_VTU_FUNC0_EG_MODE_PORT_MASK(port);
	reg |= QCA8386_VTU_FUNC0_EG_MODE_PORT_NOT(port);

	del = true;
	for (i = 0; i < QCA8386_NUM_PORTS; i++) {
		mask = QCA8386_VTU_FUNC0_EG_MODE_PORT_NOT(i);
		if ((reg & mask) != mask) {
			del = false;
			break;
		}
	}

	if (del) {
		ret = qca8386_vlan_access(priv, QCA8386_VLAN_PURGE, vid);
	} else {
		ret = qca8386_write(priv, QCA8386_REG_VTU_FUNC0, reg);
		if (ret)
			goto out;
		ret = qca8386_vlan_access(priv, QCA8386_VLAN_LOAD, vid);
	}

out:
	mutex_unlock(&priv->reg_mutex);
	return ret;
}

static int qca8386_port_vlan_filtering(struct dsa_switch *ds, int port,
				       bool vlan_filtering,
				       struct netlink_ext_ack *extack)
{
	struct qca8386_priv *priv = ds->priv;

	if (rx_vlan_rss && vlan_filtering) {
		NL_SET_ERR_MSG_MOD(extack,
				   "Disable qca8386.rx_vlan_rss to use 802.1Q VLAN filtering");
		return -EOPNOTSUPP;
	}

	return qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(port),
			   QCA8386_PORT_LOOKUP_VLAN_MODE_MASK,
			   vlan_filtering ? QCA8386_PORT_LOOKUP_VLAN_MODE_SECURE
					  : QCA8386_PORT_LOOKUP_VLAN_MODE_NONE);
}

static int qca8386_port_vlan_add(struct dsa_switch *ds, int port,
				 const struct switchdev_obj_port_vlan *vlan,
				 struct netlink_ext_ack *extack)
{
	bool untagged = vlan->flags & BRIDGE_VLAN_INFO_UNTAGGED;
	bool pvid = vlan->flags & BRIDGE_VLAN_INFO_PVID;
	struct qca8386_priv *priv = ds->priv;
	int ret;

	if (rx_vlan_rss)
		return 0;

	ret = qca8386_vlan_add(priv, port, vlan->vid, untagged);
	if (ret) {
		dev_err(priv->dev, "failed to add VLAN %u to port %d (%d)\n",
			vlan->vid, port, ret);
		return ret;
	}

	if (pvid) {
		ret = qca8386_rmw(priv, QCA8386_EGRESS_VLAN(port),
				  QCA8386_EGREES_VLAN_PORT_MASK(port),
				  QCA8386_EGREES_VLAN_PORT(port, vlan->vid));
		if (ret)
			return ret;

		ret = qca8386_write(priv, QCA8386_REG_PORT_VLAN_CTRL0(port),
				    QCA8386_PORT_VLAN_CVID(vlan->vid) |
				    QCA8386_PORT_VLAN_SVID(vlan->vid));
	}

	return ret;
}

static int qca8386_port_vlan_del(struct dsa_switch *ds, int port,
				 const struct switchdev_obj_port_vlan *vlan)
{
	struct qca8386_priv *priv = ds->priv;
	int ret;

	if (rx_vlan_rss)
		return 0;

	ret = qca8386_vlan_del(priv, port, vlan->vid);
	if (ret)
		dev_err(priv->dev, "failed to delete VLAN %u from port %d (%d)\n",
			vlan->vid, port, ret);

	return ret;
}

static void qca8386_phylink_get_caps(struct dsa_switch *ds, int port,
				     struct phylink_config *config)
{
	switch (port) {
	case QCA8386_CPU_PORT:
		__set_bit(PHY_INTERFACE_MODE_SGMII, config->supported_interfaces);
		__set_bit(PHY_INTERFACE_MODE_2500BASEX, config->supported_interfaces);
		break;
	case 1:
	case 2:
	case 3:
	case 4:
		__set_bit(PHY_INTERFACE_MODE_SGMII, config->supported_interfaces);
		__set_bit(PHY_INTERFACE_MODE_2500BASEX, config->supported_interfaces);
		break;
	default:
		dev_warn(ds->dev, "invalid port %d\n", port);
		return;
	}

	config->mac_capabilities = MAC_ASYM_PAUSE | MAC_SYM_PAUSE |
				   MAC_10 | MAC_100 | MAC_1000FD | MAC_2500FD;
}

static void
qca8386_phylink_mac_config(struct phylink_config *config, unsigned int mode,
			   const struct phylink_link_state *state)
{

}

static void
qca8386_phylink_mac_link_down(struct phylink_config *config, unsigned int mode,
			      phy_interface_t interface)
{
	struct dsa_port *dp = dsa_phylink_to_port(config);
	struct qca8386_priv *priv = dp->ds->priv;

	qca8386_port_set_status(priv, dp->index, 0);
}

static void
qca8386_phylink_mac_link_up(struct phylink_config *config,
			    struct phy_device *phydev, unsigned int mode,
			    phy_interface_t interface, int speed, int duplex,
			    bool tx_pause, bool rx_pause)
{
	struct dsa_port *dp = dsa_phylink_to_port(config);
	struct qca8386_priv *priv = dp->ds->priv;
	int port = dp->index;
	u32 reg;

	if (!dsa_port_is_cpu(dp))
		qca8386_port_clk_rate_set(priv, port, speed);

	if (phylink_autoneg_inband(mode)) {
		reg = QCA8386_PORT_STATUS_LINK_AUTO;
	} else {
		switch (speed) {
		case SPEED_10:
			reg = QCA8386_PORT_STATUS_SPEED_10;
			break;
		case SPEED_100:
			reg = QCA8386_PORT_STATUS_SPEED_100;
			break;
		case SPEED_1000:
			reg = QCA8386_PORT_STATUS_SPEED_1000;
			break;
		case SPEED_2500:

			reg = QCA8386_PORT_STATUS_SPEED_2500;
			break;
		default:
			reg = QCA8386_PORT_STATUS_LINK_AUTO;
			break;
		}

		if (duplex == DUPLEX_FULL)
			reg |= QCA8386_PORT_STATUS_DUPLEX;

		if (rx_pause || dsa_port_is_cpu(dp))
			reg |= QCA8386_PORT_STATUS_RXFLOW;

		if (tx_pause || dsa_port_is_cpu(dp))
			reg |= QCA8386_PORT_STATUS_TXFLOW;
	}

	reg |= QCA8386_PORT_STATUS_TXMAC | QCA8386_PORT_STATUS_RXMAC;

	qca8386_write(priv, QCA8386_REG_PORT_STATUS(port), reg);
}

static const struct phylink_mac_ops qca8386_phylink_mac_ops = {
	.mac_config	= qca8386_phylink_mac_config,
	.mac_link_down	= qca8386_phylink_mac_link_down,
	.mac_link_up	= qca8386_phylink_mac_link_up,
};

static int qca8386_port_enable(struct dsa_switch *ds, int port,
			       struct phy_device *phy)
{
	qca8386_port_set_status(ds->priv, port, 1);

	return 0;
}

static void qca8386_port_disable(struct dsa_switch *ds, int port)
{
	qca8386_port_set_status(ds->priv, port, 0);
}

static void qca8386_port_stp_state_set(struct dsa_switch *ds, int port, u8 state)
{
	struct qca8386_priv *priv = ds->priv;
	u32 stp_state;

	switch (state) {
	case BR_STATE_DISABLED:
		stp_state = QCA8386_PORT_LOOKUP_STATE_DISABLED;
		break;
	case BR_STATE_BLOCKING:
		stp_state = QCA8386_PORT_LOOKUP_STATE_BLOCKING;
		break;
	case BR_STATE_LISTENING:
		stp_state = QCA8386_PORT_LOOKUP_STATE_LISTENING;
		break;
	case BR_STATE_LEARNING:
		stp_state = QCA8386_PORT_LOOKUP_STATE_LEARNING;
		break;
	case BR_STATE_FORWARDING:
	default:
		stp_state = QCA8386_PORT_LOOKUP_STATE_FORWARD;
		break;
	}

	qca8386_rmw(priv, QCA8386_PORT_LOOKUP_CTRL(port),
		    QCA8386_PORT_LOOKUP_STATE_MASK, stp_state);
}

static const struct dsa_switch_ops qca8386_switch_ops = {
	.get_tag_protocol	= qca8386_get_tag_protocol,
	.connect_tag_protocol	= qca8386_connect_tag_protocol,
	.setup			= qca8386_setup,
	.phylink_get_caps	= qca8386_phylink_get_caps,
	.port_enable		= qca8386_port_enable,
	.port_disable		= qca8386_port_disable,
	.port_stp_state_set	= qca8386_port_stp_state_set,
	.port_bridge_join	= qca8386_port_bridge_join,
	.port_bridge_leave	= qca8386_port_bridge_leave,
	.port_vlan_filtering	= qca8386_port_vlan_filtering,
	.port_vlan_add		= qca8386_port_vlan_add,
	.port_vlan_del		= qca8386_port_vlan_del,
};

static int qca8386_sw_probe(struct mdio_device *mdiodev)
{
	struct qca8386_priv *priv;
	int ret, i;

	priv = devm_kzalloc(&mdiodev->dev, sizeof(*priv), GFP_KERNEL);
	if (!priv)
		return -ENOMEM;

	priv->dev = &mdiodev->dev;
	priv->bus = mdiodev->bus;
	priv->info = of_device_get_match_data(priv->dev);
	if (!priv->info)
		return -EINVAL;

	for (i = 0; i < QCA8386_NUM_RESETS; i++)
		priv->resets[i].id = qca8386_reset_names[i];

	ret = devm_reset_control_bulk_get_optional_exclusive(priv->dev,
							     QCA8386_NUM_RESETS,
						    priv->resets);
	if (ret)
		return dev_err_probe(priv->dev, ret,
				     "failed to get switch core/MAC resets\n");

	for (i = 0; i < QCA8386_NUM_CLKS; i++)
		priv->clks[i].id = qca8386_clk_names[i];

	ret = devm_clk_bulk_get_optional(priv->dev, QCA8386_NUM_CLKS,
					 priv->clks);
	if (ret)
		return dev_err_probe(priv->dev, ret,
				     "failed to get port datapath clocks\n");

	priv->regmap = devm_regmap_init(priv->dev, NULL, priv,
					&qca8386_regmap_config);
	if (IS_ERR(priv->regmap)) {
		dev_err(priv->dev, "regmap initialization failed\n");
		return PTR_ERR(priv->regmap);
	}

	mutex_init(&priv->reg_mutex);

	ret = qca8386_read_switch_id(priv);
	if (ret)
		return ret;

	priv->ds = devm_kzalloc(priv->dev, sizeof(*priv->ds), GFP_KERNEL);
	if (!priv->ds)
		return -ENOMEM;

	priv->ds->dev = priv->dev;
	priv->ds->num_ports = QCA8386_NUM_PORTS;
	priv->ds->priv = priv;
	priv->ds->ops = &qca8386_switch_ops;
	priv->ds->phylink_mac_ops = &qca8386_phylink_mac_ops;

	dev_set_drvdata(priv->dev, priv);

	ret = dsa_register_switch(priv->ds);
	if (ret)
		return ret;

	qca8386_debugfs_init(priv);

	return 0;
}

static void qca8386_sw_remove(struct mdio_device *mdiodev)
{
	struct qca8386_priv *priv = dev_get_drvdata(&mdiodev->dev);
	int i;

	if (!priv)
		return;

	debugfs_remove_recursive(priv->debugfs);

	for (i = 0; i < QCA8386_NUM_PORTS; i++)
		qca8386_port_set_status(priv, i, 0);

	dsa_unregister_switch(priv->ds);

	clk_bulk_disable_unprepare(QCA8386_NUM_CLKS, priv->clks);
}

static void qca8386_sw_shutdown(struct mdio_device *mdiodev)
{
	struct qca8386_priv *priv = dev_get_drvdata(&mdiodev->dev);

	if (!priv)
		return;

	dsa_switch_shutdown(priv->ds);

	dev_set_drvdata(&mdiodev->dev, NULL);
}

static const struct qca8386_info qca8386 = {
	.id = QCA8386_ID,
	.name = "qca8386",
};

static const struct of_device_id qca8386_of_match[] = {
	{ .compatible = "qcom,qca8386", .data = &qca8386 },
	{ .compatible = "qca,qca8386", .data = &qca8386 },
	{  },
};
MODULE_DEVICE_TABLE(of, qca8386_of_match);

static struct mdio_driver qca8386_driver = {
	.probe = qca8386_sw_probe,
	.remove = qca8386_sw_remove,
	.shutdown = qca8386_sw_shutdown,
	.mdiodrv.driver = {
		.name = "qca8386",
		.of_match_table = qca8386_of_match,
	},
};

mdio_module_driver(qca8386_driver);

MODULE_AUTHOR("SPNMX57 OpenWrt port");
MODULE_AUTHOR("Mercusys MR47BE v2 OpenWrt port");
MODULE_DESCRIPTION("Driver for QCA8386 ethernet switch");
MODULE_LICENSE("GPL");
