package routing;

import java.util.ArrayList;
import java.util.Collection;
import java.util.List;
import java.util.Random;

import core.Connection;
import core.DTNHost;
import core.Message;
import core.Settings;
import core.SimClock;

/**
 * BatonRelay (Algorithm 1 of the manuscript). On every contact the two nodes
 * exchange their mobility levels mu; the carrier n_i forwards a copy of each
 * message to n_j if mu(n_j) > T_i = mu(n_i), and keeps carrying its own copy.
 * Messages are always delivered directly when the destination is met.
 *
 * Mobility levels follow the node group ID prefix:
 * f (fixed) = 1, p (pedestrian) = 2, c (car) = 3, b (bus) = 4.
 *
 * Settings (namespace BatonRelayRouter):
 *   mode = oracle | reversed | noisy | random
 *   confusion1..confusion4 = row of P(perceived level | true level), noisy mode
 *   resampleInterval = seconds between context re-inferences (noisy/random)
 *   seed = random seed for perceived levels
 */
public class BatonRelayRouter extends ActiveRouter {
	public static final String NS = "BatonRelayRouter";
	private static final int LEVELS = 4;

	private String mode;
	private double[][] confusion;
	private double resampleInterval;
	private long seed;

	private Random rng;
	private int perceived = -1;
	private double nextResample = -1;

	public BatonRelayRouter(Settings s) {
		super(s);
		Settings bs = new Settings(NS);
		mode = bs.getSetting("mode", "oracle");
		resampleInterval = bs.getDouble("resampleInterval", 120);
		seed = bs.getInt("seed", 0);
		confusion = new double[LEVELS][];
		if (mode.equals("noisy")) {
			for (int i = 0; i < LEVELS; i++) {
				confusion[i] = bs.getCsvDoubles("confusion" + (i + 1), LEVELS);
			}
		}
	}

	protected BatonRelayRouter(BatonRelayRouter r) {
		super(r);
		mode = r.mode;
		confusion = r.confusion;
		resampleInterval = r.resampleInterval;
		seed = r.seed;
	}

	/** Ground-truth mobility level from the group ID. */
	private static int trueLevel(DTNHost h) {
		switch (h.toString().charAt(0)) {
			case 'f': return 1;
			case 'p': return 2;
			case 'c': return 3;
			case 'b': return 4;
			default: throw new IllegalStateException("Unknown group " + h);
		}
	}

	/** Mobility level this node advertises at contact time. */
	public int level() {
		if (mode.equals("oracle") || mode.equals("reversed")) {
			return trueLevel(getHost());
		}
		if (rng == null) {
			rng = new Random(seed * 7919L + getHost().getAddress());
		}
		if (SimClock.getTime() >= nextResample) {
			if (mode.equals("random")) {
				perceived = 1 + rng.nextInt(LEVELS);
			} else {
				double[] row = confusion[trueLevel(getHost()) - 1];
				double u = rng.nextDouble(), acc = 0;
				perceived = LEVELS;
				for (int k = 0; k < LEVELS; k++) {
					acc += row[k];
					if (u < acc) { perceived = k + 1; break; }
				}
			}
			nextResample = SimClock.getTime() + resampleInterval;
		}
		return perceived;
	}

	private boolean isBetterCarrier(DTNHost other) {
		int mine = level();
		int theirs = ((BatonRelayRouter) other.getRouter()).level();
		return mode.equals("reversed") ? theirs < mine : theirs > mine;
	}

	@Override
	public void update() {
		super.update();
		if (isTransferring() || !canStartTransfer()) {
			return;
		}
		if (exchangeDeliverableMessages() != null) {
			return;
		}
		Collection<Message> msgs = getMessageCollection();
		if (msgs.isEmpty()) {
			return;
		}
		List<Message> sorted = sortByQueueMode(new ArrayList<Message>(msgs));
		for (Connection con : getConnections()) {
			if (isBetterCarrier(con.getOtherNode(getHost()))
					&& tryAllMessages(con, sorted) != null) {
				return;
			}
		}
	}

	@Override
	public BatonRelayRouter replicate() {
		return new BatonRelayRouter(this);
	}
}
