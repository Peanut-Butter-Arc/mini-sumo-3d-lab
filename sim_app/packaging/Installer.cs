using System;
using System.Diagnostics;
using System.Drawing;
using System.IO;
using System.IO.Compression;
using System.Management;
using System.Reflection;
using System.Runtime.InteropServices;
using System.Threading.Tasks;
using System.Windows.Forms;
using Microsoft.Win32;

[assembly: AssemblyTitle("Mini-Sumo 3D Lab Setup")]
[assembly: AssemblyProduct("Mini-Sumo 3D Lab v3.9.0")]
[assembly: AssemblyVersion("3.9.0.0")]

namespace MiniSumoSetup
{
    static class Program
    {
        [STAThread]
        static void Main()
        {
            Application.EnableVisualStyles();
            Application.SetCompatibleTextRenderingDefault(false);
            Application.Run(new SetupForm());
        }
    }

    public class SetupForm : Form
    {
        private TextBox txtDir;
        private CheckBox chkDesktop, chkStart, chkLaunch;
        private ProgressBar bar;
        private Label lblStatus, lblHw;
        private Button btnInstall, btnBrowse, btnClose;

        private readonly string defaultDir = Path.Combine(
            Environment.GetFolderPath(Environment.SpecialFolder.LocalApplicationData),
            "Programs",
            "MiniSumo3DLab"
        );

        public SetupForm()
        {
            Text = "Mini-Sumo 3D Lab v3.9.0 — Instalador";
            ClientSize = new Size(540, 368);
            FormBorderStyle = FormBorderStyle.FixedDialog;
            MaximizeBox = false;
            StartPosition = FormStartPosition.CenterScreen;
            BackColor = Color.FromArgb(12, 17, 24);
            ForeColor = Color.FromArgb(238, 243, 248);
            Font = new Font("Segoe UI", 9.5f);
            try { Icon = Icon.ExtractAssociatedIcon(Application.ExecutablePath); } catch { }

            var header = new Panel { Dock = DockStyle.Top, Height = 74, BackColor = Color.FromArgb(18, 25, 35) };
            var lblTitle = new Label
            {
                Text = "Mini-Sumo 3D Lab v3.9.0",
                Font = new Font("Segoe UI", 16f, FontStyle.Bold),
                ForeColor = Color.FromArgb(20, 184, 166),
                Location = new Point(22, 14),
                AutoSize = true
            };
            var lblSub = new Label
            {
                Text = "Potencias y Componentes Reales · MDDRC5/L298N/DRV8871 · 3S LiPo · 15 Robots",
                Font = new Font("Segoe UI", 8.5f),
                ForeColor = Color.FromArgb(148, 163, 184),
                Location = new Point(24, 46),
                AutoSize = true
            };
            header.Controls.Add(lblTitle);
            header.Controls.Add(lblSub);
            Controls.Add(header);

            lblHw = new Label
            {
                Text = "Detectando hardware de tu PC...",
                Location = new Point(24, 88),
                Size = new Size(492, 40),
                BackColor = Color.FromArgb(20, 28, 39),
                ForeColor = Color.FromArgb(125, 211, 252),
                Padding = new Padding(10, 6, 10, 6),
                Font = new Font("Segoe UI", 8.5f)
            };
            Controls.Add(lblHw);

            var lblDir = new Label { Text = "Carpeta de instalación (no requiere Administrador):", Location = new Point(24, 140), AutoSize = true };
            Controls.Add(lblDir);

            txtDir = new TextBox
            {
                Text = defaultDir,
                Location = new Point(24, 164),
                Size = new Size(402, 26),
                BackColor = Color.FromArgb(16, 22, 30),
                ForeColor = Color.White,
                BorderStyle = BorderStyle.FixedSingle
            };
            Controls.Add(txtDir);

            btnBrowse = new Button
            {
                Text = "Elegir…",
                Location = new Point(434, 163),
                Size = new Size(82, 26),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(35, 48, 66),
                ForeColor = Color.White
            };
            btnBrowse.FlatAppearance.BorderColor = Color.FromArgb(53, 71, 96);
            btnBrowse.Click += (s, e) =>
            {
                using (var fbd = new FolderBrowserDialog { SelectedPath = txtDir.Text })
                {
                    if (fbd.ShowDialog() == DialogResult.OK)
                        txtDir.Text = Path.Combine(fbd.SelectedPath, "MiniSumo3DLab");
                }
            };
            Controls.Add(btnBrowse);

            chkDesktop = new CheckBox { Text = "Crear acceso directo en el Escritorio", Checked = true, Location = new Point(26, 200), AutoSize = true };
            chkStart = new CheckBox { Text = "Crear acceso directo en el Menú Inicio", Checked = true, Location = new Point(26, 224), AutoSize = true };
            chkLaunch = new CheckBox { Text = "Ejecutar Mini-Sumo 3D Lab al finalizar (GPU de alto rendimiento)", Checked = true, Location = new Point(26, 248), AutoSize = true };
            Controls.Add(chkDesktop);
            Controls.Add(chkStart);
            Controls.Add(chkLaunch);

            bar = new ProgressBar { Location = new Point(24, 282), Size = new Size(492, 20), Style = ProgressBarStyle.Continuous };
            Controls.Add(bar);

            lblStatus = new Label { Text = "Listo para instalar.", Location = new Point(24, 308), Size = new Size(290, 22), ForeColor = Color.FromArgb(148, 163, 184), Font = new Font("Segoe UI", 8.5f) };
            Controls.Add(lblStatus);

            btnInstall = new Button
            {
                Text = "Instalar",
                Location = new Point(322, 316),
                Size = new Size(106, 34),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(15, 118, 110),
                ForeColor = Color.White,
                Font = new Font("Segoe UI", 9.5f, FontStyle.Bold)
            };
            btnInstall.FlatAppearance.BorderColor = Color.FromArgb(20, 184, 166);
            btnInstall.Click += BtnInstall_Click;
            Controls.Add(btnInstall);

            btnClose = new Button
            {
                Text = "Cancelar",
                Location = new Point(436, 316),
                Size = new Size(80, 34),
                FlatStyle = FlatStyle.Flat,
                BackColor = Color.FromArgb(35, 48, 66),
                ForeColor = Color.White
            };
            btnClose.FlatAppearance.BorderColor = Color.FromArgb(53, 71, 96);
            btnClose.Click += (s, e) => Close();
            Controls.Add(btnClose);

            Shown += (s, e) => Task.Run(() => DetectHw());
        }

        private void DetectHw()
        {
            string cpu = Environment.ProcessorCount + " hilos";
            string gpu = "WebGL GPU";
            try
            {
                using (var rk = Registry.LocalMachine.OpenSubKey(@"HARDWARE\DESCRIPTION\System\CentralProcessor\0"))
                    if (rk != null) cpu = rk.GetValue("ProcessorNameString", cpu).ToString().Trim() + " (" + Environment.ProcessorCount + "T)";
            }
            catch { }
            try
            {
                using (var mos = new ManagementObjectSearcher("select Name from Win32_VideoController"))
                {
                    foreach (var mo in mos.Get())
                    {
                        var n = mo["Name"] != null ? mo["Name"].ToString() : "";
                        if (n.IndexOf("NVIDIA", StringComparison.OrdinalIgnoreCase) >= 0 || n.IndexOf("RTX", StringComparison.OrdinalIgnoreCase) >= 0) { gpu = n; break; }
                        if (!string.IsNullOrEmpty(n)) gpu = n;
                    }
                }
            }
            catch { }
            BeginInvoke(new Action(() => { lblHw.Text = "CPU: " + cpu + "\r\nGPU detectada: " + gpu; }));
        }

        private async void BtnInstall_Click(object sender, EventArgs e)
        {
            string target = txtDir.Text.Trim();
            if (string.IsNullOrEmpty(target)) return;
            btnInstall.Enabled = false;
            btnBrowse.Enabled = false;
            txtDir.Enabled = false;
            btnClose.Enabled = false;
            lblStatus.Text = "Preparando instalación...";

            try
            {
                string exePath = await Task.Run(() => InstallPayload(target));
                bar.Value = 100;
                lblStatus.Text = "¡Instalación completada!";
                btnClose.Text = "Cerrar";
                btnClose.Enabled = true;

                if (chkLaunch.Checked && File.Exists(exePath))
                {
                    Process.Start(new ProcessStartInfo(exePath) { WorkingDirectory = Path.GetDirectoryName(exePath), UseShellExecute = true });
                    Close();
                }
            }
            catch (Exception ex)
            {
                lblStatus.Text = "Error en instalación.";
                btnInstall.Enabled = true;
                btnBrowse.Enabled = true;
                txtDir.Enabled = true;
                btnClose.Enabled = true;
                MessageBox.Show("Error instalando Mini-Sumo 3D Lab:\n" + ex.Message, "Setup Error", MessageBoxButtons.OK, MessageBoxIcon.Error);
            }
        }

        private string InstallPayload(string targetDir)
        {
            Directory.CreateDirectory(targetDir);
            var asm = Assembly.GetExecutingAssembly();
            using (var res = asm.GetManifestResourceStream("payload.zip"))
            {
                if (res == null) throw new Exception("No se encontró el paquete interno payload.zip.");
                using (var archive = new ZipArchive(res, ZipArchiveMode.Read))
                {
                    int total = Math.Max(1, archive.Entries.Count);
                    int done = 0;
                    foreach (var entry in archive.Entries)
                    {
                        string destPath = Path.GetFullPath(Path.Combine(targetDir, entry.FullName));
                        if (!destPath.StartsWith(Path.GetFullPath(targetDir), StringComparison.OrdinalIgnoreCase))
                            continue;
                        if (string.IsNullOrEmpty(entry.Name))
                        {
                            Directory.CreateDirectory(destPath);
                        }
                        else
                        {
                            Directory.CreateDirectory(Path.GetDirectoryName(destPath));
                            entry.ExtractToFile(destPath, true);
                        }
                        done++;
                        if (done % 10 == 0 || done == total)
                        {
                            int pct = (int)((done * 100L) / total);
                            BeginInvoke(new Action(() =>
                            {
                                bar.Value = Math.Min(99, pct);
                                lblStatus.Text = string.Format("Extrayendo {0}/{1} archivos ({2}%)…", done, total, pct);
                            }));
                        }
                    }
                }
            }

            string exePath = Path.Combine(targetDir, "MiniSumo3DLab.exe");
            string uninstPath = Path.Combine(targetDir, "Desinstalar_MiniSumo3DLab.bat");
            File.WriteAllText(uninstPath,
                "@echo off\r\n" +
                "echo Desinstalando Mini-Sumo 3D Lab...\r\n" +
                "taskkill /F /IM MiniSumo3DLab.exe >nul 2>&1\r\n" +
                "del /Q \"%USERPROFILE%\\Desktop\\Mini-Sumo 3D Lab.lnk\" >nul 2>&1\r\n" +
                "rmdir /S /Q \"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs\\Mini-Sumo 3D Lab\" >nul 2>&1\r\n" +
                "reg delete \"HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\MiniSumo3DLab\" /f >nul 2>&1\r\n" +
                "echo Listo. Puedes borrar la carpeta: " + targetDir + "\r\n" +
                "pause\r\n"
            );

            if (chkDesktop.Checked)
                CreateShortcut(Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.Desktop), "Mini-Sumo 3D Lab.lnk"), exePath, targetDir);

            if (chkStart.Checked)
            {
                string smDir = Path.Combine(Environment.GetFolderPath(Environment.SpecialFolder.StartMenu), "Programs", "Mini-Sumo 3D Lab");
                Directory.CreateDirectory(smDir);
                CreateShortcut(Path.Combine(smDir, "Mini-Sumo 3D Lab.lnk"), exePath, targetDir);
                CreateShortcut(Path.Combine(smDir, "Desinstalar Mini-Sumo 3D Lab.lnk"), uninstPath, targetDir);
            }

            try
            {
                using (var key = Registry.CurrentUser.CreateSubKey(@"Software\Microsoft\Windows\CurrentVersion\Uninstall\MiniSumo3DLab"))
                {
                    key.SetValue("DisplayName", "Mini-Sumo 3D Lab");
                    key.SetValue("DisplayVersion", "3.9.0");
                    key.SetValue("Publisher", "Peanut-Butter-Arc");
                    key.SetValue("InstallLocation", targetDir);
                    key.SetValue("DisplayIcon", exePath);
                    key.SetValue("UninstallString", "\"" + uninstPath + "\"");
                }
            }
            catch { }

            return exePath;
        }

        private static void CreateShortcut(string lnkPath, string targetPath, string workDir)
        {
            Type shellType = Type.GetTypeFromProgID("WScript.Shell");
            if (shellType == null) return;
            object shell = Activator.CreateInstance(shellType);
            object sc = shellType.InvokeMember("CreateShortcut", BindingFlags.InvokeMethod, null, shell, new object[] { lnkPath });
            Type scType = sc.GetType();
            scType.InvokeMember("TargetPath", BindingFlags.SetProperty, null, sc, new object[] { targetPath });
            scType.InvokeMember("WorkingDirectory", BindingFlags.SetProperty, null, sc, new object[] { workDir });
            scType.InvokeMember("IconLocation", BindingFlags.SetProperty, null, sc, new object[] { targetPath + ",0" });
            scType.InvokeMember("Description", BindingFlags.SetProperty, null, sc, new object[] { "Mini-Sumo 3D Lab v3.9.0 (Potencias, Drivers y Componentes Reales — 15 Robots)" });
            scType.InvokeMember("Save", BindingFlags.InvokeMethod, null, sc, null);
        }
    }
}
