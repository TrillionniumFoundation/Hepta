package io.hepta.portable;

import android.app.Activity;
import android.os.Bundle;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.graphics.Typeface;
import android.text.InputType;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;

public final class MainActivity extends Activity {
    private EditText code;
    private TextView status, report;
    private Button copy;

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        ScrollView scroll = new ScrollView(this);
        LinearLayout list = new LinearLayout(this);
        list.setOrientation(LinearLayout.VERTICAL);
        int pad = (int)(20 * getResources().getDisplayMetrics().density);
        list.setPadding(pad,pad,pad,pad);
        scroll.addView(list);
        TextView title = new TextView(this);
        title.setText("HIA  /  Local check");
        title.setTextSize(26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        list.addView(title);
        TextView hint = new TextView(this);
        hint.setText("Enter 16 lowercase hex digits. Only share your receipt if you choose.");
        list.addView(hint);
        code = new EditText(this);
        code.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        code.setSingleLine(true);
        code.setHint("Challenge");
        code.setText(saved == null ? "0123456789abcdef" : saved.getString("challenge",""));
        list.addView(code);
        Button run = new Button(this);
        run.setText("Run local check");
        run.setOnClickListener(v -> check());
        list.addView(run);
        status = new TextView(this);
        list.addView(status);
        copy = new Button(this);
        copy.setText("Copy last receipt");
        copy.setOnClickListener(v -> {
            ClipboardManager clipboard = getSystemService(ClipboardManager.class);
            clipboard.setPrimaryClip(ClipData.newPlainText("HIA result", report.getText()));
        });
        list.addView(copy);
        report = new TextView(this);
        report.setTypeface(Typeface.MONOSPACE);
        report.setTextIsSelectable(true);
        list.addView(report);
        setContentView(scroll);
        check();
    }

    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        out.putString("challenge",code.getText().toString());
    }

    private void check() {
        String x = code.getText().toString();
        String answer = x.matches("[0-9a-f]{16}") ? AppKernel.receipt(x) : null;
        status.setText(answer == null ? "Invalid challenge or failed local check"
                                      : "Passed 9 calls for " + x);
        report.setText(answer == null ? "" : answer);
        copy.setEnabled(answer!=null);
    }
}
