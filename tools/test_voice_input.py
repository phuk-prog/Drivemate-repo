"""Focused host checks; Android adapters below simulate UI events, not device recognition."""
from pathlib import Path
import subprocess
import tempfile
import unittest
ROOT=Path(__file__).resolve().parents[1]
STUBS={
'android/content/DialogInterface.java':'''package android.content; public interface DialogInterface {interface OnClickListener{void onClick(DialogInterface d,int which);}interface OnCancelListener{void onCancel(DialogInterface d);}}''',
'android/content/ActivityNotFoundException.java':'''package android.content; public class ActivityNotFoundException extends RuntimeException {}''',
'android/os/BadParcelableException.java':'''package android.os; public class BadParcelableException extends RuntimeException {}''',
'android/content/Intent.java':'''package android.content; import java.util.*; public class Intent {public final String action;public Map<String,Object> extras=new HashMap<>();public Intent(){this("");}public Intent(String action){this.action=action;}public Intent putExtra(String key,Object value){extras.put(key,value);return this;}@SuppressWarnings("unchecked") public ArrayList<String> getStringArrayListExtra(String key){return (ArrayList<String>)extras.get(key);}}''',
'android/speech/RecognizerIntent.java':'''package android.speech; public class RecognizerIntent {public static final String ACTION_RECOGNIZE_SPEECH="recognize",EXTRA_LANGUAGE_MODEL="model",LANGUAGE_MODEL_FREE_FORM="free",EXTRA_LANGUAGE="language",EXTRA_MAX_RESULTS="max",EXTRA_PREFER_OFFLINE="offline",EXTRA_PROMPT="prompt",EXTRA_RESULTS="results";}''',
'android/app/Activity.java':'''package android.app; import android.content.Intent; public class Activity {public static final int RESULT_OK=-1,RESULT_CANCELED=0;public Intent launched;public int request,launches;public RuntimeException failure;public void startActivityForResult(Intent intent,int request){if(failure!=null)throw failure;launched=intent;this.request=request;launches++;}}''',
'android/app/AlertDialog.java':'''package android.app;import android.content.DialogInterface;public class AlertDialog implements DialogInterface {public static Builder latest;public static class Builder {public String title,message;public String[] items;public DialogInterface.OnClickListener positive,negative,selection;public DialogInterface.OnCancelListener cancel;public Builder(Activity a){}public Builder setTitle(String t){title=t;return this;}public Builder setMessage(String m){message=m;return this;}public Builder setPositiveButton(String text,DialogInterface.OnClickListener l){positive=l;return this;}public Builder setNegativeButton(String text,DialogInterface.OnClickListener l){negative=l;return this;}public Builder setItems(String[] values,DialogInterface.OnClickListener l){items=values;selection=l;return this;}public Builder setOnCancelListener(DialogInterface.OnCancelListener l){cancel=l;return this;}public AlertDialog show(){latest=this;return new AlertDialog();}}}'''
}
class VoiceInputTest(unittest.TestCase):
    def test_policy_and_controller(self):
        with tempfile.TemporaryDirectory() as out:
            work=Path(out)
            for name,content in STUBS.items():
                path=work/name;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(content)
            src=ROOT/'app/src/main/java';test=ROOT/'tests/java'
            subprocess.run(['java','-m','jdk.compiler/com.sun.tools.javac.Main','-d',out,'-sourcepath',':'.join(map(str,[src,test,work])),str(test/'com/drivemate/app/VoiceSearchPolicyTest.java'),str(test/'com/drivemate/app/VoiceSearchControllerTest.java')],check=True)
            for name in ('VoiceSearchPolicyTest','VoiceSearchControllerTest'):
                subprocess.run(['java','-cp',out,'com.drivemate.app.'+name],check=True)
