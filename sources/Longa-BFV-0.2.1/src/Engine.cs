using System;
using System.IO;
using System.IO.Pipes;
using System.Threading;
using System.Threading.Tasks;
using System.Text;
using System.Diagnostics;
using System.Runtime.InteropServices;
using System.ComponentModel;

namespace Longa {
internal sealed class Engine:IDisposable {
    const string Expected="3b05bed4dcbfcaf2cea3de786486d8bcc0354582b104a31db67c3a7c27ff9b2c";
    public static string FileName{get{return Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"engine","sing-box.exe");}}
    internal static FileStream Verified() {
        var f=new FileStream(FileName,FileMode.Open,FileAccess.Read,FileShare.Read);
        try {
            Support.Require(Support.Hash(f)==Expected,"网络组件版本不一致，请重新解压完整的 0.2.1 包。");
            return f;
        }catch{f.Dispose();throw;}
    }
    // A single child with its own hidden console. No services, system proxy or config file.
    [StructLayout(LayoutKind.Sequential)] struct StartInfo {
        public int cb; public IntPtr reserved,desktop,title;public int x,y,w,h,cols,rows,attribute,flags;
        public short show,cbReserved; public IntPtr more,input,output,error;
    }
    [StructLayout(LayoutKind.Sequential)]struct Pi {public IntPtr process,thread;public uint pid,tid;}
    [DllImport("kernel32.dll",SetLastError=true,CharSet=CharSet.Unicode)]
    static extern bool CreateProcessW(string app,StringBuilder cmd,IntPtr pa,IntPtr ta,bool inherit,uint flags,IntPtr env,string dir,ref StartInfo si,out Pi pi);
    [DllImport("kernel32.dll")]static extern IntPtr CreateJobObjectW(IntPtr sa,IntPtr name);
    [DllImport("kernel32.dll")]static extern bool SetInformationJobObject(IntPtr job,int kind,IntPtr data,uint size);
    [DllImport("kernel32.dll")]static extern bool AssignProcessToJobObject(IntPtr job,IntPtr process);
    [DllImport("kernel32.dll")]static extern bool CloseHandle(IntPtr handle);
    [DllImport("kernel32.dll")]static extern uint ResumeThread(IntPtr thread);
    [DllImport("kernel32.dll")]static extern bool TerminateProcess(IntPtr p,uint code);
    [DllImport("kernel32.dll")]static extern bool AttachConsole(uint pid);
    [DllImport("kernel32.dll")]static extern bool FreeConsole();
    [DllImport("kernel32.dll")]static extern uint GetConsoleProcessList([Out] uint[] ids,uint size);
    [DllImport("kernel32.dll")]static extern bool SetConsoleCtrlHandler(IntPtr handler,bool add);
    [DllImport("kernel32.dll")]static extern bool GenerateConsoleCtrlEvent(uint code,uint group);
    [DllImport("kernel32.dll")]static extern uint WaitForSingleObject(IntPtr h,uint timeout);
    FileStream locked;IntPtr job;Pi handles;
    AnonymousPipeServerStream logs;
    public volatile bool Ready,Matched,SeenPort;
    public volatile string Problem="";
    public bool Alive{get{return handles.process!=IntPtr.Zero&&WaitForSingleObject(handles.process,0)==258;}}
    public Engine(MatchPlan plan) {
        Support.Require(Support.IsAdmin(),"好友端请右键以管理员身份运行 LongaLAN.exe，房主无需管理员权限。");
        Support.Require(Support.Running(),"请先用原版 TONGA 启动 BFV 并停在大厅。");
        plan.VerifyNetwork();
        Start(plan.Config(),plan.HostIP+":"+plan.Port,plan.GameIP+":"+plan.Port);
    }
#if TEST
    internal static void LocalTest(string config,string target,string original,Action<Engine> act){
        using(var e=new Engine()){
            e.Start(config,target,original);act(e);
        }
    }
    Engine(){}
#endif
    void Start(string config,string target,string original){
        try {
            locked=Verified();
            job=CreateJobObjectW(IntPtr.Zero,IntPtr.Zero);
            const int size=144; // JOBOBJECT_EXTENDED_LIMIT_INFORMATION, x64
            IntPtr data=Marshal.AllocHGlobal(size);
            try {
                Marshal.Copy(new byte[size],0,data,size);
                Marshal.WriteInt32(data,16,0x2000); // JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
                Support.Require(job!=IntPtr.Zero&&SetInformationJobObject(job,9,data,size),"无法设置退出清理，未启用。");
            }finally{Marshal.FreeHGlobal(data);}
            using(var stdin=new AnonymousPipeServerStream(PipeDirection.Out,HandleInheritability.Inheritable)){
                logs=new AnonymousPipeServerStream(PipeDirection.In,HandleInheritability.Inheritable);
                var si=new StartInfo{cb=Marshal.SizeOf(typeof(StartInfo)),show=0,flags=0x101,
                    input=stdin.ClientSafePipeHandle.DangerousGetHandle(),output=logs.ClientSafePipeHandle.DangerousGetHandle(),error=logs.ClientSafePipeHandle.DangerousGetHandle()};
                var line=new StringBuilder("\""+FileName+"\" run -c stdin --disable-color");
                // Start suspended until job membership is guaranteed.
                if(!CreateProcessW(FileName,line,IntPtr.Zero,IntPtr.Zero,true,0x14,IntPtr.Zero,Path.GetDirectoryName(FileName),ref si,out handles))
                    throw new Win32Exception(Marshal.GetLastWin32Error());
                stdin.DisposeLocalCopyOfClientHandle();logs.DisposeLocalCopyOfClientHandle();
                if(!AssignProcessToJobObject(job,handles.process)||ResumeThread(handles.thread)==uint.MaxValue){
                    TerminateProcess(handles.process,1);
                    throw new InvalidDataException("网络组件无法加入退出清理任务。");
                }
                CloseHandle(handles.thread);handles.thread=IntPtr.Zero;
                var pipe=logs;
                Task.Run(()=>Read(pipe,target,original));
                var data8=Encoding.UTF8.GetBytes(config);
                stdin.Write(data8,0,data8.Length);
            }
        }catch{Dispose();throw;}
    }
    void Read(Stream stream,string target,string original){
        try{
            using(var sr=new StreamReader(stream,Encoding.UTF8)){
                for(string s;(s=sr.ReadLine())!=null;){
                    if(s.Contains("sing-box started"))Ready=true;
                    if(s.Contains("outbound/direct[game-lan]")&&s.EndsWith("packet connection to "+target,StringComparison.Ordinal))Matched=true;
                    if(s.Contains("[game-in]")&&s.EndsWith("inbound packet connection to "+original,StringComparison.Ordinal))SeenPort=true;
                    if(s.Contains("FATAL")||s.Contains("ERROR")){
                        Problem=s.Contains("tun")||s.Contains("adapter")?"临时网卡启动异常，请检查权限和其他 VPN。":
                         s.Contains("bind")?"无法绑定已选网卡，请核对网卡状态。":"网络组件报告错误，请检查网卡和版本。";
                    }
                }
            }
        }catch(IOException){}catch(ObjectDisposedException){}
    }
    public void Dispose(){
        if(Alive&&AttachConsole(handles.pid)){
            try{
                var ids=new uint[3];
                uint count=GetConsoleProcessList(ids,3);
                if(count==2&&Array.IndexOf(ids,handles.pid)>=0&&Array.IndexOf(ids,(uint)Process.GetCurrentProcess().Id)>=0&&
                    SetConsoleCtrlHandler(IntPtr.Zero,true)){
                    GenerateConsoleCtrlEvent(0,0);
                    WaitForSingleObject(handles.process,2500);
                }
            }finally{FreeConsole();}
        }
        if(job!=IntPtr.Zero){CloseHandle(job);job=IntPtr.Zero;}
        if(handles.process!=IntPtr.Zero){
            WaitForSingleObject(handles.process,800);
            CloseHandle(handles.process);handles.process=IntPtr.Zero;
        }
        if(handles.thread!=IntPtr.Zero){CloseHandle(handles.thread);handles.thread=IntPtr.Zero;}
        if(logs!=null){logs.Dispose();logs=null;}
        if(locked!=null){locked.Dispose();locked=null;}
    }
}
}
