Add-Type @"
using System;
using System.Runtime.InteropServices;
public class Screen {
    [DllImport("user32.dll")]
    public static extern int SendMessage(IntPtr hWnd, int Msg, int wParam, int lParam);
}
"@

# -1 = HWND_BROADCAST, 0x0112 = WM_SYSCOMMAND, 0xF170 = SC_MONITORPOWER, 2 = OFF
[Screen]::SendMessage([IntPtr]::new(-1), 0x0112, 0xF170, 2)
