package org.trillionnium.hia.audit.scalar;

import android.app.Activity;
import android.graphics.Typeface;
import android.os.Build;
import android.os.Bundle;
import android.os.Process;
import android.system.Os;
import android.system.OsConstants;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import org.trillionnium.hia.ScalarDemo;

/** Offline test-only consumer of the unchanged HIA scalar AAR. */
public final class ScalarCheck extends Activity implements android.view.View.OnClickListener {
    private static final int PRIMARY = 0xff112c41;
    private static final int ACCENT = 0xff006d6d;
    private static final int MUTED = 0xff496073;
    private LinearLayout column;
    private TextView status, detail;
    private int runs;

    private int dp(int n) {
        return Math.round(n * getResources().getDisplayMetrics().density);
    }

    private TextView text(String label, int size, int color, int top, boolean bold) {
        TextView view = new TextView(this);
        view.setText(label);
        view.setTextColor(color);
        view.setTextSize(size);
        view.setLineSpacing(dp(2), 1);
        view.setPadding(0, dp(top), 0, 0);
        if (bold) view.setTypeface(Typeface.DEFAULT_BOLD);
        column.addView(view);
        return view;
    }

    @Override protected void onCreate(Bundle state) {
        super.onCreate(state);
        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(0xfff5f9fa);
        scroll.setFitsSystemWindows(true);
        column = new LinearLayout(this);
        column.setOrientation(LinearLayout.VERTICAL);
        column.setPadding(dp(24), dp(32), dp(24), dp(40));
        scroll.addView(column);
        text("HEPTA   /   HIA     01", 14, ACCENT, 0, true);
        text("ARM64 算术自检", 27, PRIMARY, 20, true);
        text("通过 JNI 调用 11 个 HIA 函数，逐项核对 868 个输入的返回值。", 16, MUTED, 10, false);
        status = text("正在核对", 30, PRIMARY, 30, true);
        detail = text("", 16, MUTED, 8, false);
        text("系统环境", 17, PRIMARY, 32, true);
        text("Android API " + Build.VERSION.SDK_INT + "    /    " + (Process.is64Bit() ? "64 位进程" : "32 位进程")
             + "\n内存页大小   " + Os.sysconf(OsConstants._SC_PAGESIZE) + " 字节"
             + "\n库架构   arm64-v8a    /    cb9167f", 15, MUTED, 8, false);
        Button button = new Button(this);
        button.setAllCaps(false);
        button.setText("重新自检");
        button.setTextColor(0xffffffff);
        button.setTextSize(16);
        button.setBackgroundColor(ACCENT);
        LinearLayout.LayoutParams layout = new LinearLayout.LayoutParams(
            ViewGroup.LayoutParams.MATCH_PARENT, dp(52));
        layout.setMargins(0, dp(28), 0, 0);
        column.addView(button, layout);
        button.setOnClickListener(this);
        text("仅测本次加载的标量函数。本应用不联网，也不保留历史结果。", 14, MUTED, 20, false);
        setContentView(scroll);
        runCheck();
    }

    @Override public void onClick(android.view.View view) { runCheck(); }

    private void runCheck() {
        runs++;
        try {
            int passed = ScalarDemo.selfCheck();
            if (passed != 868) throw new AssertionError("count " + passed);
            status.setTextColor(ACCENT);
            status.setText("通过   868 / 868");
            detail.setText("本次进程的第 " + runs + " 轮全部匹配。");
        } catch (LinkageError | AssertionError | RuntimeException problem) {
            status.setTextColor(0xff9f431f);
            status.setText("自检未通过");
            detail.setText(problem.getClass().getSimpleName() + "\n" + problem.getMessage());
        }
    }
}
