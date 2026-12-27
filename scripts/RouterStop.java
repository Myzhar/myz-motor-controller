import app.freerouting.Freerouting;
import app.freerouting.core.RoutingJob;
import app.freerouting.interactive.HeadlessBoardManager;
import app.freerouting.management.RoutingJobScheduler;
import java.io.FileOutputStream;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/**
 * Starts Freerouting 2.1.0 and stops it at the end of a good pass. Freerouting 2.1.0 ignores its own pass limit,
 * and at the job timeout it saves the board in the middle of a pass, with ripped-up tracks.
 *
 * usage: java -cp freerouting.jar RouterStop.java (open connections) (passes) (Freerouting options)
 * Freerouting also exports the board object it started with, not the restored one it scores, so the session file is
 * written again here from the final board.
 *
 * Stops when at most that many connections are open, or, after that many passes, at the best count seen so far.
 */
public class RouterStop {
  static int best = Integer.MAX_VALUE;
  static volatile RoutingJob current;

  public static void main(String[] args) throws Exception {
    int target = Integer.parseInt(args[0]), passes = Integer.parseInt(args[1]);
    Pattern line = Pattern.compile("pass #(\\d+) .*\\((\\d+) unrouted");
    Thread hook = new Thread(() -> {
      try {
        RoutingJob job = null;
        while (job == null) {
          Thread.sleep(20);
          RoutingJob[] jobs = RoutingJobScheduler.getInstance().listJobs();
          job = jobs.length > 0 ? jobs[0] : null;
        }
        final RoutingJob j = current = job;
        // called by the routing thread between two passes, so the board is complete
        j.addLogEntryAddedEventListener(e -> {
          Matcher m = line.matcher(e.getLogEntry().getMessage());
          if (!m.find()) return;
          int pass = Integer.parseInt(m.group(1)), open = Integer.parseInt(m.group(2));
          best = Math.min(best, open);
          if (open <= target || (pass >= passes && open == best)) {
            System.out.println("RouterStop: stop after pass " + pass + ", " + open + " open");
            j.routerSettings.set_stop_pass_no(j.routerSettings.get_start_pass_no());
          }
        });
        System.out.println("RouterStop: attached");
      } catch (Exception e) {
        e.printStackTrace();
      }
    });
    hook.setDaemon(true);
    hook.start();
    String out = args[java.util.Arrays.asList(args).indexOf("-do") + 1];
    Runtime.getRuntime().addShutdownHook(new Thread(() -> {
      try (FileOutputStream f = new FileOutputStream(out)) {
        HeadlessBoardManager m = new HeadlessBoardManager(java.util.Locale.ENGLISH, current);
        m.replaceRoutingBoard(current.board);
        boolean ok = m.saveAsSpecctraSessionSes(f, "board");
        System.out.println("RouterStop: final board written " + ok + ", open connections "
            + current.board.get_statistics().connections.incompleteCount);
      } catch (Exception e) {
        e.printStackTrace();
      }
    }));
    Freerouting.main(java.util.Arrays.copyOfRange(args, 2, args.length));
  }
}
