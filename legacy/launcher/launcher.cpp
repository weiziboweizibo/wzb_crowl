// launcher.cpp
// 桌面宠物 - C++ 一键启动器
// 功能: 系统托盘 + 一键启动/退出 Python后端 + UE5游戏 + Electron前端
//
// 编译: cl /EHsc /O2 /DUNICODE /D_UNICODE /utf-8 launcher.cpp user32.lib shell32.lib advapi32.lib ws2_32.lib /link /SUBSYSTEM:WINDOWS resource.res

#ifndef UNICODE
#define UNICODE
#endif
#ifndef _UNICODE
#define _UNICODE
#endif

#define WIN32_LEAN_AND_MEAN
#include <winsock2.h>
#include <windows.h>
#include <shellapi.h>
#include <commctrl.h>
#include <string>
#include <vector>
#include <future>
#include <tlhelp32.h>
#include <stdlib.h>
#include <fstream>
#include <sstream>
#include <chrono>
#include <ctime>
#include <locale>
#include <mutex>

#pragma comment(lib, "comctl32.lib")
#pragma comment(lib, "gdi32.lib")

#define IDI_APP_ICON        101
#define ID_TRAY_START     1001
#define ID_TRAY_STOP      1002
#define ID_TRAY_EXIT      1003
#define ID_TRAY_ABOUT     1004
#define ID_TRAY_ELECTRON  1005
#define ID_TRAY_UE5       1006
#define ID_TRAY_FALLBACK_DISABLE 1007   // 禁用本地降级（默认，使用远程服务器）
#define ID_TRAY_FALLBACK_ENABLE  1008   // 启用本地降级（启动本地 LM Studio/SearXNG 作为离线兜底）
#define WM_TRAYMESSAGE    (WM_USER + 1)
#define WM_RESTART_ALL    (WM_USER + 2)   // 新实例请求已有实例重启所有进程
#define WM_UPDATE_PROGRESS (WM_USER + 10) // 更新进度条窗口

// 远程服务器地址（服务器化改造后承担 LLM/搜索/STT/TTS/记忆系统）
#define REMOTE_SERVER_IP   L"XXX.XX.XX.XX"
#define REMOTE_SERVER_PORT 9000

HINSTANCE g_hInst = nullptr;
HWND g_hWnd = nullptr;
NOTIFYICONDATAW g_nid = {};

// 渲染后端选择: true = Electron, false = UE5
bool g_useElectronRenderer = true;

// 本地降级模式: false = 默认使用远程服务器, true = 启动本地 LM Studio/SearXNG 作为离线兜底
bool g_enableLocalFallback = false;

// 日志文件写入互斥锁（避免多线程并发写入交错）
std::mutex g_logMutex;

struct ProcessInfo
{
    std::wstring name;
    std::wstring path;
    std::wstring args;
    std::wstring workDir;
    PROCESS_INFORMATION pi;
    bool started = false;
    DWORD lastError = 0;
};

std::vector<ProcessInfo> g_processes;

std::wstring GetExeDir()
{
    wchar_t buf[MAX_PATH];
    GetModuleFileNameW(nullptr, buf, MAX_PATH);
    std::wstring path(buf);
    size_t pos = path.find_last_of(L"\\/");
    if (pos != std::wstring::npos)
        path = path.substr(0, pos);
    return path;
}

// 宽字符串转 UTF-8 字符串（用于日志文件写入，避免中文乱码）
std::string WideToUtf8(const std::wstring& wstr)
{
    if (wstr.empty()) return std::string();
    int len = WideCharToMultiByte(CP_UTF8, 0, wstr.c_str(), (int)wstr.size(),
                                  nullptr, 0, nullptr, nullptr);
    if (len <= 0) return std::string();
    std::string result(len, '\0');
    WideCharToMultiByte(CP_UTF8, 0, wstr.c_str(), (int)wstr.size(),
                        &result[0], len, nullptr, nullptr);
    return result;
}

// 日志级别枚举
enum class LogLevel
{
    Info,
    Warning,
    Error
};

// 写入日志文件（launcher.log，与 exe 同目录）
// 格式: [YYYY-MM-DD HH:MM:SS] [LEVEL] message
// 线程安全：使用 g_logMutex 保护并发写入
void WriteLog(LogLevel level, const std::wstring& message)
{
    std::lock_guard<std::mutex> lock(g_logMutex);

    try
    {
        std::wstring logPath = GetExeDir() + L"\\launcher.log";

        // 获取当前时间
        auto now = std::chrono::system_clock::now();
        std::time_t nowTime = std::chrono::system_clock::to_time_t(now);
        std::tm tmStruct;
        localtime_s(&tmStruct, &nowTime);

        char timeBuf[32];
        std::strftime(timeBuf, sizeof(timeBuf), "%Y-%m-%d %H:%M:%S", &tmStruct);

        // 日志级别字符串
        const char* levelStr = "INFO";
        switch (level)
        {
        case LogLevel::Warning: levelStr = "WARNING"; break;
        case LogLevel::Error:   levelStr = "ERROR";   break;
        case LogLevel::Info:    levelStr = "INFO";    break;
        }

        // 以 UTF-8 追加写入
        std::ofstream ofs(logPath, std::ios::app);
        if (ofs.is_open())
        {
            ofs.imbue(std::locale(".UTF-8"));
            ofs << "[" << timeBuf << "] [" << levelStr << "] "
                << WideToUtf8(message) << "\n";
            ofs.close();
        }

        // 同时输出到调试器（方便在 VS 调试时查看）
        std::wstring dbgLine = L"[DesktopPetLauncher] [" +
            std::wstring(timeBuf, timeBuf + std::strlen(timeBuf)) +
            L"] [" + std::wstring(levelStr, levelStr + std::strlen(levelStr)) +
            L"] " + message + L"\n";
        OutputDebugStringW(dbgLine.c_str());
    }
    catch (...)
    {
        // 日志本身不能影响主流程，吞掉所有异常
    }
}

// 便捷重载：支持 std::string 参数
void WriteLog(LogLevel level, const std::string& message)
{
    WriteLog(level, std::wstring(message.begin(), message.end()));
}

// 自动查找可用的 Python 解释器路径
// 优先 pythonw.exe（无窗口），回退到 python.exe
std::wstring FindPythonPath()
{
    std::vector<std::wstring> candidates;

    // 1. 用户 LOCALAPPDATA 中的 Python（微软商店/官方安装器默认位置）
    wchar_t localAppData[MAX_PATH];
    if (GetEnvironmentVariableW(L"LOCALAPPDATA", localAppData, MAX_PATH) > 0)
    {
        std::wstring base(localAppData);
        for (int ver : {312, 311, 310, 39, 38})
        {
            candidates.push_back(base + L"\\Programs\\Python\\Python" + std::to_wstring(ver) + L"\\pythonw.exe");
            candidates.push_back(base + L"\\Programs\\Python\\Python" + std::to_wstring(ver) + L"\\python.exe");
        }
        candidates.push_back(base + L"\\Microsoft\\WindowsApps\\python.exe");
    }

    // 2. 系统盘根目录常见安装
    for (int ver : {312, 311, 310, 39, 38})
    {
        candidates.push_back(L"C:\\Python" + std::to_wstring(ver) + L"\\pythonw.exe");
        candidates.push_back(L"C:\\Python" + std::to_wstring(ver) + L"\\python.exe");
    }

    // 3. Anaconda / Miniconda 常见安装路径（按查找速度排序）
    std::vector<std::wstring> condaBases;
    wchar_t userProfile[MAX_PATH];
    if (GetEnvironmentVariableW(L"USERPROFILE", userProfile, MAX_PATH) > 0)
    {
        condaBases.push_back(std::wstring(userProfile) + L"\\anaconda3");
        condaBases.push_back(std::wstring(userProfile) + L"\\miniconda3");
        condaBases.push_back(std::wstring(userProfile) + L"\\miniforge3");
    }
    condaBases.push_back(L"C:\\Anaconda3");
    condaBases.push_back(L"C:\\ProgramData\\Anaconda3");
    condaBases.push_back(L"C:\\miniconda3");
    condaBases.push_back(L"C:\\miniforge3");
    condaBases.push_back(L"D:\\anaconda2025");
    condaBases.push_back(L"D:\\Anaconda3");
    condaBases.push_back(L"D:\\miniconda3");
    condaBases.push_back(L"D:\\miniforge3");
    for (const auto& base : condaBases)
    {
        candidates.push_back(base + L"\\pythonw.exe");
        candidates.push_back(base + L"\\python.exe");
    }

    for (const auto& p : candidates)
    {
        if (GetFileAttributesW(p.c_str()) != INVALID_FILE_ATTRIBUTES)
            return p;
    }

    return L"";
}

// 将 Win32 错误码格式化为可读文本
std::wstring FormatWin32Error(DWORD err)
{
    wchar_t* buf = nullptr;
    FormatMessageW(
        FORMAT_MESSAGE_ALLOCATE_BUFFER | FORMAT_MESSAGE_FROM_SYSTEM | FORMAT_MESSAGE_IGNORE_INSERTS,
        nullptr, err, MAKELANGID(LANG_NEUTRAL, SUBLANG_DEFAULT),
        (LPWSTR)&buf, 0, nullptr);
    if (buf)
    {
        std::wstring msg(buf);
        LocalFree(buf);
        // 去掉末尾换行
        while (!msg.empty() && (msg.back() == L'\n' || msg.back() == L'\r'))
            msg.pop_back();
        return msg;
    }
    return L"未知错误";
}

bool FindProcessByName(const std::wstring& name)
{
    HANDLE hSnapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (hSnapshot == INVALID_HANDLE_VALUE) return false;
    PROCESSENTRY32W pe = { sizeof(pe) };
    bool found = false;
    if (Process32FirstW(hSnapshot, &pe))
    {
        do
        {
            if (_wcsicmp(pe.szExeFile, name.c_str()) == 0)
            {
                found = true;
                break;
            }
        } while (Process32NextW(hSnapshot, &pe));
    }
    CloseHandle(hSnapshot);
    return found;
}

bool StartProcess(ProcessInfo& proc, bool showWindow = false, const std::wstring& logPath = L"")
{
    STARTUPINFOW si = { sizeof(si) };
    si.dwFlags = STARTF_USESHOWWINDOW;
    si.wShowWindow = showWindow ? SW_SHOW : SW_HIDE;

    std::wstring cmd = L"\"" + proc.path + L"\" " + proc.args;

    std::wstring workDir = proc.workDir.empty() ? GetExeDir() : proc.workDir;

    DWORD creationFlags = CREATE_NEW_PROCESS_GROUP;
    if (!showWindow)
    {
        creationFlags |= CREATE_NO_WINDOW;
    }

    HANDLE hLogFile = nullptr;
    if (!logPath.empty())
    {
        hLogFile = CreateFileW(logPath.c_str(), GENERIC_WRITE,
                               FILE_SHARE_READ | FILE_SHARE_WRITE,
                               nullptr, CREATE_ALWAYS,
                               FILE_ATTRIBUTE_NORMAL, nullptr);
        if (hLogFile != INVALID_HANDLE_VALUE)
        {
            si.dwFlags |= STARTF_USESTDHANDLES;
            si.hStdOutput = hLogFile;
            si.hStdError = hLogFile;
            SetHandleInformation(hLogFile, HANDLE_FLAG_INHERIT, HANDLE_FLAG_INHERIT);
        }
    }

    BOOL ok = CreateProcessW(nullptr, &cmd[0], nullptr, nullptr, TRUE,
                             creationFlags, nullptr,
                             workDir.c_str(), &si, &proc.pi);

    if (ok)
    {
        proc.started = true;
    }
    else
    {
        proc.lastError = GetLastError();
    }

    // 父进程不需要保留日志句柄（子进程已继承）
    if (hLogFile && hLogFile != INVALID_HANDLE_VALUE)
    {
        CloseHandle(hLogFile);
    }

    return proc.started;
}

void StopProcess(ProcessInfo& proc)
{
    if (proc.started && proc.pi.hProcess)
    {
        TerminateProcess(proc.pi.hProcess, 0);
        CloseHandle(proc.pi.hProcess);
        CloseHandle(proc.pi.hThread);
        proc.started = false;
    }
}

bool IsProcessRunning(const ProcessInfo& proc)
{
    if (!proc.started) return false;
    DWORD code;
    if (GetExitCodeProcess(proc.pi.hProcess, &code))
        return code == STILL_ACTIVE;
    return false;
}

void KillProcessByName(const std::wstring& name)
{
    HANDLE hSnapshot = CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS, 0);
    if (hSnapshot == INVALID_HANDLE_VALUE) return;
    PROCESSENTRY32W pe = { sizeof(pe) };
    if (Process32FirstW(hSnapshot, &pe))
    {
        do
        {
            if (_wcsicmp(pe.szExeFile, name.c_str()) == 0)
            {
                HANDLE hProc = OpenProcess(PROCESS_TERMINATE, FALSE, pe.th32ProcessID);
                if (hProc)
                {
                    TerminateProcess(hProc, 0);
                    CloseHandle(hProc);
                }
            }
        } while (Process32NextW(hSnapshot, &pe));
    }
    CloseHandle(hSnapshot);
}

// 检查本地端口是否在监听（非阻塞，单次 TCP 探测）
bool IsPortListening(USHORT port)
{
    WSADATA wsaData;
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0)
        return false;

    sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = inet_addr("XXX.XX.XX.XX");

    bool result = false;
    SOCKET sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (sock != INVALID_SOCKET)
    {
        // 缩短单次探测超时，未监听端口时快速返回
        DWORD timeout = 300;
        setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (const char*)&timeout, sizeof(timeout));
        setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout, sizeof(timeout));
        result = (connect(sock, (sockaddr*)&addr, sizeof(addr)) == 0);
        closesocket(sock);
    }

    WSACleanup();
    return result;
}

// 等待本地端口就绪（TCP 探测，每 200ms 重试）
bool WaitForPortReady(USHORT port, int timeoutMs = 30000)
{
    WSADATA wsaData;
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0)
        return false;

    sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(port);
    addr.sin_addr.s_addr = inet_addr("XXX.XX.XX.XX");

    int elapsed = 0;
    while (elapsed < timeoutMs)
    {
        SOCKET sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
        if (sock != INVALID_SOCKET)
        {
            // 缩短单次探测超时，加快轮询
            DWORD sendTimeout = 300;
            setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (const char*)&sendTimeout, sizeof(sendTimeout));
            setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (const char*)&sendTimeout, sizeof(sendTimeout));

            if (connect(sock, (sockaddr*)&addr, sizeof(addr)) == 0)
            {
                closesocket(sock);
                WSACleanup();
                return true;
            }
            closesocket(sock);
        }

        Sleep(200);
        elapsed += 200;
    }

    WSACleanup();
    return false;
}

// 检测远程服务器 XXX.XX.XX.XX:9000 是否可达（Winsock TCP 探测，超时 2 秒）
// 服务器化改造后承担 LLM 推理/网络搜索/STT/TTS/对话历史/记忆系统等核心功能
bool CheckServerReachable()
{
    WSADATA wsaData;
    if (WSAStartup(MAKEWORD(2, 2), &wsaData) != 0)
    {
        WriteLog(LogLevel::Error, L"CheckServerReachable: WSAStartup 失败");
        return false;
    }

    bool reachable = false;
    SOCKET sock = socket(AF_INET, SOCK_STREAM, IPPROTO_TCP);
    if (sock == INVALID_SOCKET)
    {
        WriteLog(LogLevel::Error, L"CheckServerReachable: socket() 创建失败, WSAError=" +
                 std::to_wstring(WSAGetLastError()));
        WSACleanup();
        return false;
    }

    // 设置发送/接收超时为 2 秒
    DWORD timeout = 2000;
    setsockopt(sock, SOL_SOCKET, SO_SNDTIMEO, (const char*)&timeout, sizeof(timeout));
    setsockopt(sock, SOL_SOCKET, SO_RCVTIMEO, (const char*)&timeout, sizeof(timeout));

    sockaddr_in addr;
    addr.sin_family = AF_INET;
    addr.sin_port = htons(REMOTE_SERVER_PORT);
    addr.sin_addr.s_addr = inet_addr("XXX.XX.XX.XX");

    int ret = connect(sock, (sockaddr*)&addr, sizeof(addr));
    if (ret == 0)
    {
        reachable = true;
    }
    else
    {
        int err = WSAGetLastError();
        WriteLog(LogLevel::Warning, L"CheckServerReachable: connect 失败, WSAError=" +
                 std::to_wstring(err) + L" (" + FormatWin32Error(err) + L")");
    }

    closesocket(sock);
    WSACleanup();
    return reachable;
}

// 查找 LM Studio 安装路径
std::wstring FindLMStudioPath()
{
    std::vector<std::wstring> candidates;

    // 1. LOCALAPPDATA 中的 LM Studio（默认安装位置）
    wchar_t localAppData[MAX_PATH];
    if (GetEnvironmentVariableW(L"LOCALAPPDATA", localAppData, MAX_PATH) > 0)
    {
        std::wstring base(localAppData);
        candidates.push_back(base + L"\\Programs\\LM Studio\\LM Studio.exe");
    }

    // 2. USERPROFILE 路径（部分版本安装在此）
    wchar_t userProfile[MAX_PATH];
    if (GetEnvironmentVariableW(L"USERPROFILE", userProfile, MAX_PATH) > 0)
    {
        std::wstring base(userProfile);
        candidates.push_back(base + L"\\AppData\\Local\\Programs\\LM Studio\\LM Studio.exe");
    }

    for (const auto& p : candidates)
    {
        if (GetFileAttributesW(p.c_str()) != INVALID_FILE_ATTRIBUTES)
            return p;
    }

    return L"";
}

std::wstring FindUnrealEditorPath()
{
    HKEY hKey = nullptr;
    std::wstring installDir;

    if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\EpicGames\\Unreal Engine\\5.8", 0, KEY_READ, &hKey) == ERROR_SUCCESS)
    {
        wchar_t buf[MAX_PATH];
        DWORD bufSize = sizeof(buf);
        if (RegQueryValueExW(hKey, L"InstalledDirectory", nullptr, nullptr, (LPBYTE)buf, &bufSize) == ERROR_SUCCESS)
        {
            installDir = buf;
        }
        RegCloseKey(hKey);
    }

    if (installDir.empty())
    {
        if (RegOpenKeyExW(HKEY_LOCAL_MACHINE, L"SOFTWARE\\EpicGames\\Unreal Engine\\5.7", 0, KEY_READ, &hKey) == ERROR_SUCCESS)
        {
            wchar_t buf[MAX_PATH];
            DWORD bufSize = sizeof(buf);
            if (RegQueryValueExW(hKey, L"InstalledDirectory", nullptr, nullptr, (LPBYTE)buf, &bufSize) == ERROR_SUCCESS)
            {
                installDir = buf;
            }
            RegCloseKey(hKey);
        }
    }

    if (!installDir.empty())
    {
        std::wstring editorPath = installDir + L"\\Engine\\Binaries\\Win64\\UnrealEditor.exe";
        if (GetFileAttributesW(editorPath.c_str()) != INVALID_FILE_ATTRIBUTES)
        {
            return editorPath;
        }
    }

    return L"";
}

// ====== 原生 Win32 启动进度窗口 ======

static HWND g_hProgressWnd = nullptr;
static HWND g_hProgressBar = nullptr;
static HWND g_hProgressText = nullptr;

LRESULT CALLBACK ProgressWndProc(HWND hWnd, UINT msg, WPARAM wParam, LPARAM lParam)
{
    switch (msg)
    {
    case WM_DESTROY:
        g_hProgressWnd = nullptr;
        g_hProgressBar = nullptr;
        g_hProgressText = nullptr;
        // 进度窗口是辅助窗口，不调用 PostQuitMessage，避免退出主消息循环
        return 0;
    case WM_CLOSE:
        // 用户关闭进度窗口时不退出启动器，仅隐藏窗口
        ShowWindow(hWnd, SW_HIDE);
        return 0;
    }
    return DefWindowProcW(hWnd, msg, wParam, lParam);
}

void ShowProgressWindow()
{
    if (g_hProgressWnd && IsWindow(g_hProgressWnd))
    {
        ShowWindow(g_hProgressWnd, SW_SHOW);
        return;
    }

    // 注册进度窗口类
    WNDCLASSEXW wc = {};
    wc.cbSize = sizeof(wc);
    wc.lpfnWndProc = ProgressWndProc;
    wc.hInstance = g_hInst;
    wc.hIcon = LoadIconW(g_hInst, MAKEINTRESOURCEW(IDI_APP_ICON));
    wc.hCursor = LoadCursorW(nullptr, IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    wc.lpszClassName = L"CrowlProgressWindow";
    RegisterClassExW(&wc);

    // 主窗口：浅蓝白配色
    int width = 420;
    int height = 160;
    int screenW = GetSystemMetrics(SM_CXSCREEN);
    int screenH = GetSystemMetrics(SM_CYSCREEN);
    int x = (screenW - width) / 2;
    int y = (screenH - height) / 2;

    g_hProgressWnd = CreateWindowExW(
        WS_EX_DLGMODALFRAME | WS_EX_TOPMOST,
        L"CrowlProgressWindow",
        L"Crowl 启动器",
        WS_VISIBLE | WS_POPUP | WS_CAPTION,
        x, y, width, height,
        nullptr, nullptr, g_hInst, nullptr);

    if (!g_hProgressWnd)
    {
        WriteLog(LogLevel::Warning, L"创建启动进度窗口失败，错误码 " + std::to_wstring(GetLastError()));
        return;
    }

    // 进度文字
    g_hProgressText = CreateWindowW(
        L"STATIC", L"正在初始化...",
        WS_VISIBLE | WS_CHILD | SS_CENTER,
        20, 20, width - 40, 22,
        g_hProgressWnd, nullptr, g_hInst, nullptr);

    // 进度条
    g_hProgressBar = CreateWindowExW(
        0, PROGRESS_CLASSW, nullptr,
        WS_VISIBLE | WS_CHILD | PBS_SMOOTH,
        30, 60, width - 60, 24,
        g_hProgressWnd, nullptr, g_hInst, nullptr);

    SendMessageW(g_hProgressBar, PBM_SETRANGE, 0, MAKELPARAM(0, 100));
    SendMessageW(g_hProgressBar, PBM_SETPOS, 0, 0);

    // 百分比文字
    CreateWindowW(
        L"STATIC", L"0%",
        WS_VISIBLE | WS_CHILD | SS_CENTER,
        30, 95, width - 60, 20,
        g_hProgressWnd, nullptr, g_hInst, nullptr);

    // 设置字体
    HFONT hFont = (HFONT)GetStockObject(DEFAULT_GUI_FONT);
    SendMessageW(g_hProgressText, WM_SETFONT, (WPARAM)hFont, TRUE);

    ShowWindow(g_hProgressWnd, SW_SHOW);
    UpdateWindow(g_hProgressWnd);
}

void UpdateProgress(int percent, const std::wstring& text)
{
    percent = max(0, min(100, percent));

    if (g_hProgressBar && IsWindow(g_hProgressBar))
    {
        SendMessageW(g_hProgressBar, PBM_SETPOS, (WPARAM)percent, 0);
    }

    if (g_hProgressText && IsWindow(g_hProgressText))
    {
        SetWindowTextW(g_hProgressText, text.c_str());
    }

    if (g_hProgressWnd && IsWindow(g_hProgressWnd))
    {
        SetWindowTextW(g_hProgressWnd, (L"Crowl 启动器 - " + text).c_str());
        UpdateWindow(g_hProgressWnd);
    }

    // 处理窗口消息，避免界面假死
    MSG msg;
    while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE))
    {
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}

void CloseProgressWindow()
{
    if (g_hProgressBar && IsWindow(g_hProgressBar))
    {
        SendMessageW(g_hProgressBar, PBM_SETPOS, 100, 0);
    }
    if (g_hProgressText && IsWindow(g_hProgressText))
    {
        SetWindowTextW(g_hProgressText, L"启动完成！");
    }
    UpdateWindow(g_hProgressWnd);
    Sleep(300);

    if (g_hProgressWnd && IsWindow(g_hProgressWnd))
    {
        DestroyWindow(g_hProgressWnd);
    }
    g_hProgressWnd = nullptr;
    g_hProgressBar = nullptr;
    g_hProgressText = nullptr;
}

void StartAll()
{
    std::wstring baseDir = GetExeDir();

    // 记录当前启动模式（默认使用远程服务器 / 本地降级模式）
    WriteLog(LogLevel::Info,
        g_enableLocalFallback
            ? L"=== StartAll 开始：本地降级模式（启动本地 LM Studio/SearXNG 作为离线兜底）==="
            : L"=== StartAll 开始：默认模式（使用远程服务器 XXX.XX.XX.XX:9000）===");

    ShowProgressWindow();
    UpdateProgress(5, L"正在清理残留进程...");

    // ====== 服务器连通性检测（仅默认模式下进行，降级模式无需检测）======
    if (!g_enableLocalFallback)
    {
        UpdateProgress(8, L"正在检测远程服务器连通性...");
        WriteLog(LogLevel::Info, L"开始检测远程服务器 XXX.XX.XX.XX:9000 连通性...");
        bool serverOk = CheckServerReachable();
        if (serverOk)
        {
            WriteLog(LogLevel::Info, L"远程服务器 XXX.XX.XX.XX:9000 可达");
        }
        else
        {
            WriteLog(LogLevel::Error, L"远程服务器 XXX.XX.XX.XX:9000 不可达");
            std::wstring warning =
                L"远程服务器 XXX.XX.XX.XX:9000 不可达，对话功能将不可用。\n\n"
                L"建议：\n"
                L"1. 检查网络连接\n"
                L"2. 在托盘菜单中启用「本地降级模式」\n"
                L"3. 确认服务器已部署并运行\n\n"
                L"是否继续启动？（选择「否」将中止启动）";
            int choice = MessageBoxW(g_hWnd, warning.c_str(),
                L"启动器 - 服务器不可达", MB_ICONWARNING | MB_YESNO);
            if (choice != IDYES)
            {
                WriteLog(LogLevel::Warning, L"用户在服务器不可达警告框中选择「否」，中止启动");
                CloseProgressWindow();
                Shell_NotifyIconW(NIM_MODIFY, &g_nid);
                return;
            }
            WriteLog(LogLevel::Warning, L"用户在服务器不可达警告框中选择「是」，继续启动");
        }
    }
    else
    {
        WriteLog(LogLevel::Info, L"本地降级模式已启用，跳过远程服务器连通性检测");
    }

    // 先清理所有可能残留的相关进程，确保每次启动都是全新后端
    for (auto& proc : g_processes)
    {
        StopProcess(proc);
    }
    g_processes.clear();

    KillProcessByName(L"DesktopPet.exe");
    KillProcessByName(L"UnrealEditor.exe");
    KillProcessByName(L"electron.exe");
    // 注意：LM Studio 为可选依赖（支持远程后端），不再在开头无条件杀死，
    // 而是在确认需要启动新实例时，在对应分支内清理旧进程。
    WriteLog(LogLevel::Info, L"已清理残留进程（DesktopPet/UnrealEditor/electron）");

    // 等待端口释放，避免旧服务仍在监听导致新服务启动失败
    // 已缩短：现在不再无条件杀死 LM Studio，清理范围变小
    Sleep(500);

    // 自动查找 Python 解释器，避免依赖 PATH 环境变量
    UpdateProgress(10, L"正在查找 Python 环境...");
    std::wstring pythonPath = FindPythonPath();
    if (pythonPath.empty())
    {
        pythonPath = L"python.exe"; // 最后回退到 PATH 查找
        WriteLog(LogLevel::Warning, L"未找到 Python 解释器，回退到 PATH 中的 python.exe");
    }
    else
    {
        WriteLog(LogLevel::Info, L"找到 Python 解释器: " + pythonPath);
    }

    // ====== 启动核心服务 ======
    // CreateProcessW 本身是毫秒级操作，顺序启动即可；
    // 真正耗时的是等待端口就绪，这部分用 std::async 并发等待。

    bool needSearxng = false;
    bool searxngStarted = false;
    std::wstring searxngDir = baseDir + L"\\searxng-master";

    // 默认模式（非降级）：跳过 SearXNG 启动（由远程服务器处理网络搜索）
    // 本地降级模式：保留原有 SearXNG 启动逻辑
    if (g_enableLocalFallback)
    {
        if (GetFileAttributesW(searxngDir.c_str()) != INVALID_FILE_ATTRIBUTES && !IsPortListening(8888))
        {
            needSearxng = true;
            UpdateProgress(20, L"正在启动 SearXNG 搜索引擎...");
            WriteLog(LogLevel::Info, L"启动 SearXNG 搜索引擎（本地降级模式）...");
            SetEnvironmentVariableW(L"SEARXNG_SETTINGS_PATH", L"searxng_settings.yml");

            ProcessInfo searxng;
            searxng.name = L"SearXNG 搜索引擎";
            searxng.path = pythonPath;
            searxng.args = L"-m searx.webapp";
            searxng.workDir = searxngDir;
            g_processes.push_back(searxng);
            std::wstring searxngLogPath = baseDir + L"\\searxng_launcher.log";
            searxngStarted = StartProcess(g_processes.back(), false, searxngLogPath);
            if (!searxngStarted)
            {
                std::wstring msg = L"SearXNG 搜索引擎启动失败 (错误码 " +
                    std::to_wstring(g_processes.back().lastError) + L")\n" +
                    L"联网搜索功能将不可用，其他功能不受影响。";
                WriteLog(LogLevel::Error, L"SearXNG 启动失败，错误码 " +
                         std::to_wstring(g_processes.back().lastError) + L": " +
                         FormatWin32Error(g_processes.back().lastError));
                MessageBoxW(g_hWnd, msg.c_str(), L"桌面宠物启动器", MB_ICONWARNING);
            }
            else
            {
                WriteLog(LogLevel::Info, L"SearXNG 进程已启动，等待端口就绪");
            }
        }
        else if (IsPortListening(8888))
        {
            WriteLog(LogLevel::Info, L"SearXNG 已在运行（端口 8888 监听中），跳过启动");
        }
        else
        {
            WriteLog(LogLevel::Warning, L"未找到 SearXNG 目录: " + searxngDir + L"，跳过本地搜索引擎启动");
        }
    }
    else
    {
        WriteLog(LogLevel::Info, L"默认模式：跳过本地 SearXNG 启动（由远程服务器处理网络搜索）");
    }

    // LM Studio：仅在本地降级模式下启动
    // 默认模式不需要本地模型，由远程服务器处理 LLM 推理
    if (g_enableLocalFallback)
    {
        if (!IsPortListening(12345))
        {
            std::wstring lmStudioPath = FindLMStudioPath();
            if (!lmStudioPath.empty())
            {
                UpdateProgress(30, L"正在启动 LM Studio...");
                WriteLog(LogLevel::Info, L"启动 LM Studio（本地降级模式）: " + lmStudioPath);
                KillProcessByName(L"LM Studio.exe");
                Sleep(300);

                ProcessInfo lmstudio;
                lmstudio.name = L"LM Studio";
                lmstudio.path = lmStudioPath;
                lmstudio.args = L"";
                lmstudio.workDir = L"";
                g_processes.push_back(lmstudio);
                bool lmStarted = StartProcess(g_processes.back(), true); // 显示 LM Studio 窗口，失败不阻塞
                if (lmStarted)
                {
                    WriteLog(LogLevel::Info, L"LM Studio 进程已启动");
                }
                else
                {
                    WriteLog(LogLevel::Warning, L"LM Studio 进程启动失败，错误码 " +
                             std::to_wstring(g_processes.back().lastError));
                }
            }
            else
            {
                WriteLog(LogLevel::Warning, L"未找到 LM Studio 安装路径，跳过本地模型启动（可使用远程后端）");
            }
        }
        else
        {
            WriteLog(LogLevel::Info, L"LM Studio 已在运行（端口 12345 监听中），跳过启动");
        }
    }
    else
    {
        WriteLog(LogLevel::Info, L"默认模式：跳过本地 LM Studio 启动（由远程服务器处理 LLM 推理）");
    }

    // Python 后端（两种模式都需要启动，作为本地代理 + 本地 MCP 工具）
    UpdateProgress(40, L"正在启动 Python 后端...");
    WriteLog(LogLevel::Info, L"启动 Python 后端（本地代理 + MCP 工具）...");
    ProcessInfo backend;
    backend.name = L"Python 后端";
    backend.path = pythonPath;
    backend.args = L"-m uvicorn main:app --host XXX.XX.XX.XX --port 8001";
    backend.workDir = baseDir + L"\\backend";
    g_processes.push_back(backend);
    ProcessInfo* pBackend = &g_processes.back();

    // 将 Python 后端的 stdout/stderr 重定向到日志文件，便于调试启动失败问题
    std::wstring backendLogPath = baseDir + L"\\backend_launcher.log";
    WriteLog(LogLevel::Info, L"Python 后端日志将写入: " + backendLogPath);
    bool backendStarted = StartProcess(*pBackend, false, backendLogPath);
    pBackend->started = backendStarted;

    std::wstring backendErrorDetail;
    if (!backendStarted)
    {
        WriteLog(LogLevel::Error, L"Python 后端进程启动失败，错误码 " +
                 std::to_wstring(pBackend->lastError) + L": " +
                 FormatWin32Error(pBackend->lastError));
        backendErrorDetail = L"无法启动 Python 进程：" + pBackend->path + L"\n" +
                             L"错误码 " + std::to_wstring(pBackend->lastError) + L": " +
                             FormatWin32Error(pBackend->lastError) + L"\n\n" +
                             L"常见原因：\n" +
                             L"1. Python 未安装或未加入系统 PATH\n" +
                             L"2. uvicorn/fastapi 依赖未安装（在 backend 目录执行 pip install -r requirements.txt）\n" +
                             L"3. 杀毒软件拦截了 python.exe";
    }
    else
    {
        WriteLog(LogLevel::Info, L"Python 后端进程已启动，等待端口 8001 就绪");
    }

    // 并发等待必要端口就绪（SearXNG + Python 后端），LM Studio 不等待
    UpdateProgress(50, L"正在等待服务就绪...");
    auto futureSearxng = std::async(std::launch::async, [&]()
    {
        if (needSearxng && searxngStarted)
        {
            WriteLog(LogLevel::Info, L"等待 SearXNG 就绪 (端口 8888)...");
            // SearXNG 通常 3-8 秒内就绪，超过 12 秒视为失败
            return WaitForPortReady(8888, 12000);
        }
        return true;
    });

    auto futureBackend = std::async(std::launch::async, [&]()
    {
        if (backendStarted)
        {
            WriteLog(LogLevel::Info, L"等待 Python 后端就绪 (端口 8001)...");
            return WaitForPortReady(8001, 30000);
        }
        return false;
    });

    bool searxngReady = futureSearxng.get();
    bool backendReady = futureBackend.get();

    if (needSearxng)
    {
        if (searxngReady)
        {
            WriteLog(LogLevel::Info, L"SearXNG 已就绪 (端口 8888)");
        }
        else
        {
            WriteLog(LogLevel::Warning, L"SearXNG 启动超时（12 秒内未就绪），联网搜索功能可能不可用");
            std::wstring msg = L"SearXNG 搜索引擎未在 12 秒内就绪，联网搜索功能可能不可用。\n\n"
                               L"可检查日志文件：searxng_launcher.log\n"
                               L"常见原因：\n"
                               L"1. 首次启动 SearXNG 加载较慢\n"
                               L"2. 端口 8888 被其他程序占用\n"
                               L"3. SearXNG 配置或依赖异常";
            CloseProgressWindow();
            MessageBoxW(g_hWnd, msg.c_str(), L"桌面宠物启动器", MB_ICONWARNING);
        }
    }

    if (backendStarted)
    {
        bool backendAlive = IsProcessRunning(*pBackend);
        if (!backendReady || !backendAlive)
        {
            WriteLog(LogLevel::Error, L"Python 后端就绪检查失败: backendReady=" +
                     std::to_wstring(backendReady ? 1 : 0) + L", backendAlive=" +
                     std::to_wstring(backendAlive ? 1 : 0));
            std::wstring msg = L"Python 后端启动失败，请检查后端配置或端口 8001 是否被占用。\n\n";
            msg += L"Python 路径: " + pBackend->path + L"\n";
            if (!backendErrorDetail.empty())
                msg += backendErrorDetail;
            CloseProgressWindow();
            MessageBoxW(g_hWnd, msg.c_str(), L"桌面宠物启动器", MB_ICONWARNING);
        }
        else
        {
            WriteLog(LogLevel::Info, L"Python 后端已就绪 (端口 8001)");
        }
    }
    else
    {
        CloseProgressWindow();
        MessageBoxW(g_hWnd, backendErrorDetail.c_str(), L"桌面宠物启动器", MB_ICONWARNING);
    }

    // ====== 2. 渲染后端 (Electron 或 UE5) ======
    UpdateProgress(80, L"正在启动渲染窗口...");
    WriteLog(LogLevel::Info,
        g_useElectronRenderer
            ? L"渲染后端: Electron"
            : L"渲染后端: UE5");
    if (g_useElectronRenderer)
    {
        // Electron 渲染模式 - 启动角色窗口 (index.html)
        // 使用 electron.exe 直接启动，避免 electron.cmd 弹出终端窗口
        ProcessInfo electron3d;
        electron3d.name = L"Electron 3D 渲染";
        electron3d.path = baseDir + L"\\node_modules\\electron\\dist\\electron.exe";
        electron3d.args = L"--remote-debugging-port=9222 --remote-allow-origins=* . --mode=pet";
        electron3d.workDir = baseDir;
        g_processes.push_back(electron3d);
    }
    else
    {
        // UE5 渲染模式
        ProcessInfo ue5;
        ue5.name = L"UE5 角色";
        std::wstring packagedExe = baseDir + L"\\ue_project\\Dist\\DesktopPet.exe";
        if (GetFileAttributesW(packagedExe.c_str()) != INVALID_FILE_ATTRIBUTES)
        {
            ue5.path = packagedExe;
            ue5.args = L"";
            ue5.workDir = baseDir + L"\\ue_project";
        }
        else
        {
            std::wstring editorPath = FindUnrealEditorPath();
            if (!editorPath.empty())
            {
                ue5.path = editorPath;
                ue5.args = L"\"" + baseDir + L"\\ue_project\\PetFox.uproject\" -game -ResX=600 -ResY=700 -Windowed";
                ue5.workDir = baseDir + L"\\ue_project";
            }
            else
            {
                ue5.path = L"";
            }
        }
        if (!ue5.path.empty())
        {
            g_processes.push_back(ue5);
        }
    }

    // 启动渲染后端（跳过已启动的 SearXNG / LM Studio / Python 后端）
    for (auto& proc : g_processes)
    {
        if (proc.started)
            continue;

        bool ok = StartProcess(proc);
        proc.started = ok;
        if (!ok)
        {
            WriteLog(LogLevel::Error, L"启动失败: " + proc.name +
                     L", 路径: " + proc.path +
                     L", 错误码 " + std::to_wstring(proc.lastError) +
                     L": " + FormatWin32Error(proc.lastError));
            std::wstring msg = L"启动失败: " + proc.name + L"\n路径: " + proc.path;
            MessageBoxW(g_hWnd, msg.c_str(), L"桌面宠物启动器", MB_ICONWARNING);
        }
        else
        {
            WriteLog(LogLevel::Info, L"已启动: " + proc.name + L", 路径: " + proc.path);
        }
    }

    UpdateProgress(100, L"启动完成！");
    Sleep(300); // 让用户看到完成状态
    CloseProgressWindow();

    WriteLog(LogLevel::Info, L"=== StartAll 完成 ===");

    Shell_NotifyIconW(NIM_MODIFY, &g_nid);
}

void StopAll()
{
    WriteLog(LogLevel::Info, L"=== StopAll 开始：停止所有进程 ===");

    int stoppedCount = 0;
    for (auto& proc : g_processes)
    {
        if (proc.started)
        {
            WriteLog(LogLevel::Info, L"停止进程: " + proc.name);
            StopProcess(proc);
            stoppedCount++;
        }
    }
    g_processes.clear();
    WriteLog(LogLevel::Info, L"已停止 " + std::to_wstring(stoppedCount) + L" 个子进程");

    KillProcessByName(L"python.exe");
    KillProcessByName(L"DesktopPet.exe");
    KillProcessByName(L"UnrealEditor.exe");
    KillProcessByName(L"electron.exe");
    KillProcessByName(L"LM Studio.exe");
    WriteLog(LogLevel::Info, L"已按名称清理残留进程（python/DesktopPet/UnrealEditor/electron/LM Studio）");

    Shell_NotifyIconW(NIM_MODIFY, &g_nid);
    WriteLog(LogLevel::Info, L"=== StopAll 完成 ===");
}

LRESULT CALLBACK WndProc(HWND hWnd, UINT msg, WPARAM wParam, LPARAM lParam)
{
    switch (msg)
    {
    case WM_CREATE:
    {
        g_nid.cbSize = sizeof(NOTIFYICONDATA);
        g_nid.hWnd = hWnd;
        g_nid.uID = 1;
        g_nid.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
        g_nid.uCallbackMessage = WM_TRAYMESSAGE;

        HICON hIcon = LoadIcon(g_hInst, MAKEINTRESOURCE(1));
        if (hIcon)
        {
            g_nid.hIcon = hIcon;
        }
        else
        {
            g_nid.hIcon = LoadIcon(nullptr, IDI_APPLICATION);
        }

        lstrcpynW(g_nid.szTip, L"桌面宠物启动器", 128);
        Shell_NotifyIconW(NIM_ADD, &g_nid);
    }
    break;

    case WM_TRAYMESSAGE:
    {
        if (lParam == WM_RBUTTONUP || lParam == WM_CONTEXTMENU)
        {
            POINT pt;
            GetCursorPos(&pt);
            HMENU hMenu = CreatePopupMenu();

            bool anyRunning = false;
            for (const auto& p : g_processes)
                if (IsProcessRunning(p)) { anyRunning = true; break; }

            AppendMenuW(hMenu, MF_STRING, ID_TRAY_START, L"启动桌面宠物");
            AppendMenuW(hMenu, MF_STRING, ID_TRAY_STOP, L"停止所有进程");
            AppendMenuW(hMenu, MF_SEPARATOR, 0, nullptr);

            // 渲染后端选择子菜单
            HMENU hRenderMenu = CreatePopupMenu();
            AppendMenuW(hRenderMenu, g_useElectronRenderer ? MF_STRING | MF_CHECKED : MF_STRING, ID_TRAY_ELECTRON, L"Electron 渲染");
            AppendMenuW(hRenderMenu, g_useElectronRenderer ? MF_STRING : MF_STRING | MF_CHECKED, ID_TRAY_UE5, L"UE5 渲染");
            AppendMenuW(hMenu, MF_POPUP, (UINT_PTR)hRenderMenu, L"渲染后端");

            // 本地降级模式子菜单
            HMENU hFallbackMenu = CreatePopupMenu();
            AppendMenuW(hFallbackMenu,
                g_enableLocalFallback ? MF_STRING : MF_STRING | MF_CHECKED,
                ID_TRAY_FALLBACK_DISABLE, L"禁用（默认，使用远程服务器）");
            AppendMenuW(hFallbackMenu,
                g_enableLocalFallback ? MF_STRING | MF_CHECKED : MF_STRING,
                ID_TRAY_FALLBACK_ENABLE, L"启用（启动本地 LM Studio/SearXNG 作为离线兜底）");
            AppendMenuW(hMenu, MF_POPUP, (UINT_PTR)hFallbackMenu, L"本地降级模式");

            AppendMenuW(hMenu, MF_SEPARATOR, 0, nullptr);
            AppendMenuW(hMenu, MF_STRING, ID_TRAY_ABOUT, L"关于");
            AppendMenuW(hMenu, MF_STRING, ID_TRAY_EXIT, L"退出启动器");

            SetForegroundWindow(hWnd);
            int cmd = TrackPopupMenu(hMenu,
                TPM_RETURNCMD | TPM_RIGHTBUTTON,
                pt.x, pt.y, 0, hWnd, nullptr);

            switch (cmd)
            {
            case ID_TRAY_START:
                WriteLog(LogLevel::Info, L"用户点击菜单：启动桌面宠物");
                StartAll();
                break;
            case ID_TRAY_STOP:
                WriteLog(LogLevel::Info, L"用户点击菜单：停止所有进程");
                StopAll();
                break;
            case ID_TRAY_ELECTRON:
                g_useElectronRenderer = true;
                WriteLog(LogLevel::Info, L"用户切换渲染后端: Electron");
                MessageBoxW(hWnd, L"已切换到 Electron 渲染模式\n重新启动后生效", L"渲染后端", MB_ICONINFORMATION);
                break;
            case ID_TRAY_UE5:
                g_useElectronRenderer = false;
                WriteLog(LogLevel::Info, L"用户切换渲染后端: UE5");
                MessageBoxW(hWnd, L"已切换到 UE5 渲染模式\n重新启动后生效", L"渲染后端", MB_ICONINFORMATION);
                break;
            case ID_TRAY_FALLBACK_DISABLE:
                if (g_enableLocalFallback)
                {
                    g_enableLocalFallback = false;
                    WriteLog(LogLevel::Info, L"用户禁用本地降级模式（将使用远程服务器），重新启动后生效");
                    MessageBoxW(hWnd, L"已禁用本地降级模式\n重新启动后生效\n\n后续将使用远程服务器 XXX.XX.XX.XX:9000",
                        L"本地降级模式", MB_ICONINFORMATION);
                }
                else
                {
                    WriteLog(LogLevel::Info, L"用户点击禁用本地降级模式（当前已是禁用状态，无变化）");
                }
                break;
            case ID_TRAY_FALLBACK_ENABLE:
                if (!g_enableLocalFallback)
                {
                    g_enableLocalFallback = true;
                    WriteLog(LogLevel::Info, L"用户启用本地降级模式（启动本地 LM Studio/SearXNG 作为离线兜底），重新启动后生效");
                    MessageBoxW(hWnd, L"已启用本地降级模式\n重新启动后生效\n\n后续将启动本地 LM Studio/SearXNG 作为离线兜底",
                        L"本地降级模式", MB_ICONINFORMATION);
                }
                else
                {
                    WriteLog(LogLevel::Info, L"用户点击启用本地降级模式（当前已是启用状态，无变化）");
                }
                break;
            case ID_TRAY_ABOUT:
                WriteLog(LogLevel::Info, L"用户点击菜单：关于");
                MessageBoxW(hWnd,
                    L"桌面宠物启动器 v2.0（服务器化改造版）\n\n"
                    L"默认架构：\n"
                    L"  - 服务器端（XXX.XX.XX.XX:9000）：LLM推理/网络搜索/STT/TTS/对话历史/记忆系统\n"
                    L"  - 客户端（本地 8001）：本地代理 + 本地 MCP 工具 + 本地音频/唤醒词\n"
                    L"  - 渲染前端：Electron 或 UE5\n\n"
                    L"本地降级模式：\n"
                    L"  启用后将启动本地 LM Studio(12345) + SearXNG(8888) 作为离线兜底\n\n"
                    L"右键托盘图标查看菜单\n"
                    L"可在「渲染后端」菜单中选择 Electron 或 UE5\n"
                    L"可在「本地降级模式」菜单中切换服务器/本地模式",
                    L"关于启动器", MB_ICONINFORMATION);
                break;
            case ID_TRAY_EXIT:
                WriteLog(LogLevel::Info, L"用户点击菜单：退出启动器");
                StopAll();
                Shell_NotifyIconW(NIM_DELETE, &g_nid);
                PostQuitMessage(0);
                break;
            default:
                if (cmd != 0)
                {
                    WriteLog(LogLevel::Warning, L"未处理的菜单命令 ID: " + std::to_wstring(cmd));
                }
                break;
            }
            DestroyMenu(hMenu);
        }
        else if (lParam == WM_LBUTTONDBLCLK)
        {
            WriteLog(LogLevel::Info, L"用户双击托盘图标：启动桌面宠物");
            StartAll();
        }
    }
    break;

    case WM_DESTROY:
        WriteLog(LogLevel::Info, L"窗口销毁：移除托盘图标");
        Shell_NotifyIconW(NIM_DELETE, &g_nid);
        PostQuitMessage(0);
        break;

    case WM_RESTART_ALL:
        // 收到新实例的请求：重启所有进程（含后端）
        WriteLog(LogLevel::Info, L"收到 WM_RESTART_ALL 消息：新实例请求重启所有进程");
        StartAll();
        break;

    default:
        return DefWindowProc(hWnd, msg, wParam, lParam);
    }
    return 0;
}

int WINAPI WinMain(HINSTANCE hInstance, HINSTANCE hPrev, LPSTR cmd, int show)
{
    g_hInst = hInstance;

    // 设置 UTF-8 locale，避免日志文件中文乱码
    try
    {
        std::locale::global(std::locale(".UTF-8"));
    }
    catch (...)
    {
        // 某些系统可能不支持 .UTF-8 locale，忽略错误继续运行
    }

    // 写入启动日志（分隔线便于区分多次启动）
    WriteLog(LogLevel::Info, L"");
    WriteLog(LogLevel::Info, L"========== 启动器启动 ==========");
    WriteLog(LogLevel::Info, L"启动器版本: v2.0（服务器化改造版）");
    WriteLog(LogLevel::Info,
        g_enableLocalFallback
            ? L"初始模式: 本地降级模式（启用本地 LM Studio/SearXNG）"
            : L"初始模式: 默认模式（使用远程服务器 XXX.XX.XX.XX:9000）");
    WriteLog(LogLevel::Info,
        g_useElectronRenderer
            ? L"渲染后端: Electron"
            : L"渲染后端: UE5");

    HANDLE hMutex = CreateMutexW(nullptr, TRUE, L"DesktopPetLauncherMutex");
    if (GetLastError() == ERROR_ALREADY_EXISTS)
    {
        // 启动器已在运行：通知已有实例重启所有进程（含后端），而不是仅提示
        WriteLog(LogLevel::Info, L"检测到启动器已在运行，通知已有实例重启所有进程");
        HWND hWndExisting = FindWindowW(L"DesktopPetLauncher", nullptr);
        if (hWndExisting)
        {
            PostMessageW(hWndExisting, WM_RESTART_ALL, 0, 0);
            WriteLog(LogLevel::Info, L"已发送 WM_RESTART_ALL 消息到已有实例");
        }
        else
        {
            WriteLog(LogLevel::Warning, L"已有实例窗口未找到，无法发送重启消息");
        }
        CloseHandle(hMutex);
        WriteLog(LogLevel::Info, L"新实例退出（已有实例在运行）");
        return 0;
    }
    WriteLog(LogLevel::Info, L"单实例检查通过（无已有实例）");

    WNDCLASSW wc = {0};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = hInstance;
    wc.lpszClassName = L"DesktopPetLauncher";
    wc.hbrBackground = (HBRUSH)(COLOR_WINDOW + 1);
    wc.hIcon = LoadIcon(hInstance, MAKEINTRESOURCE(1));
    RegisterClassW(&wc);
    WriteLog(LogLevel::Info, L"窗口类已注册");

    g_hWnd = CreateWindowExW(0, L"DesktopPetLauncher", L"桌面宠物启动器",
        0, 0, 0, 0, 0, HWND_MESSAGE, nullptr, hInstance, nullptr);
    WriteLog(LogLevel::Info, L"主窗口已创建，托盘图标已添加");

    StartAll();

    WriteLog(LogLevel::Info, L"进入消息循环");
    MSG msg;
    while (GetMessage(&msg, nullptr, 0, 0))
    {
        TranslateMessage(&msg);
        DispatchMessage(&msg);
    }

    WriteLog(LogLevel::Info, L"========== 启动器退出 ==========");
    CloseHandle(hMutex);
    return (int)msg.wParam;
}
