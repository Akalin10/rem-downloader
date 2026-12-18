using System;
using System.Diagnostics;
using System.IO;
using System.Windows.Forms;

internal static class Launcher
{
    [STAThread]
    internal static void Main()
    {
        string root = AppDomain.CurrentDomain.BaseDirectory;
        string python = Path.Combine(root, ".venv", "Scripts", "pythonw.exe");
        string entry = Path.Combine(root, "rem_app.py");
        if (!File.Exists(python) || !File.Exists(entry))
        {
            MessageBox.Show("请先运行 Setup-GUI.cmd 安装依赖。", "Rem Downloader",
                MessageBoxButtons.OK, MessageBoxIcon.Information);
            return;
        }
        try
        {
            var child = new ProcessStartInfo(python, "\"" + entry + "\"");
            child.WorkingDirectory = root;
            child.UseShellExecute = false;
            child.CreateNoWindow = true;
            child.EnvironmentVariables["PYTHONDONTWRITEBYTECODE"] = "1";
            using (Process.Start(child)) { }
        }
        catch (Exception ex)
        {
            MessageBox.Show(ex.Message, "Rem Downloader", MessageBoxButtons.OK, MessageBoxIcon.Error);
        }
    }
}