param([string]$Culture = 'zh-CN')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
[Console]::InputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Speech
$code = @"
using System;
using System.Speech.Recognition;
using System.Globalization;
using System.Threading;

public class WhaleVoiceBridge {
  static SpeechRecognitionEngine rec;
  static readonly object gate = new object();
  public static void Run(string culture) {
    try {
      try { rec = new SpeechRecognitionEngine(new CultureInfo(culture)); }
      catch { rec = new SpeechRecognitionEngine(); }
      rec.LoadGrammar(new DictationGrammar());
      rec.SpeechHypothesized += delegate(object s, SpeechHypothesizedEventArgs e) {
        if (e.Result != null && !string.IsNullOrEmpty(e.Result.Text)) Emit("partial", e.Result.Text, e.Result.Confidence);
      };
      rec.SpeechRecognized += delegate(object s, SpeechRecognizedEventArgs e) {
        if (e.Result != null && !string.IsNullOrEmpty(e.Result.Text)) Emit("final", e.Result.Text, e.Result.Confidence);
      };
      rec.SetInputToDefaultAudioDevice();
      rec.RecognizeAsync(RecognizeMode.Multiple);
      Emit("ready", "", 0);
      string line;
      while ((line = Console.In.ReadLine()) != null) {
        line = line.Trim().ToLowerInvariant();
        if (line == "stop") {
          try { rec.RecognizeAsyncCancel(); } catch {}
          break;
        } else if (line == "pause") {
          try { rec.RecognizeAsyncCancel(); } catch {}
          Emit("paused", "", 0);
        } else if (line == "resume") {
          try {
            try { rec.RecognizeAsyncCancel(); } catch {}
            Thread.Sleep(90);
            rec.RecognizeAsync(RecognizeMode.Multiple);
            Emit("resumed", "", 0);
          } catch (Exception ex) { Emit("error", ex.Message, 0); }
        }
      }
      try { rec.Dispose(); } catch {}
    } catch (Exception ex) { Emit("error", ex.Message, 0); }
  }
  static string Esc(string s) {
    if (s == null) return "";
    return s.Replace("\\", "\\\\").Replace("\"", "\\\"").Replace("\r", "\\r").Replace("\n", "\\n").Replace("\t", "\\t");
  }
  static void Emit(string type, string text, float conf) {
    lock (gate) {
      Console.WriteLine("{\"type\":\"" + type + "\",\"text\":\"" + Esc(text) + "\",\"confidence\":" + conf.ToString("0.00", CultureInfo.InvariantCulture) + "}");
      Console.Out.Flush();
    }
  }
}
"@
Add-Type -TypeDefinition $code -Language CSharp -ReferencedAssemblies @("System.Speech", "System", "System.Core")
[WhaleVoiceBridge]::Run($Culture)
