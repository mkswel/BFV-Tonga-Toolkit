using System;
using System.IO;
using System.Net;
using System.Net.Sockets;
using System.Threading;
using System.Threading.Tasks;
using System.Diagnostics;
using System.Text;
using System.Text.RegularExpressions;
using System.Collections.Generic;
using System.Linq;
using Json=System.Collections.Generic.Dictionary<string,object>;

namespace Longa {
internal sealed class Discovery : IDisposable {
    public const int Port=25000;
    public const int BroadcastPort=42617;
    public static byte[] Beacon(int port) { return Encoding.ASCII.GetBytes(MatchPlan.Version+"\n"+port+"\n"); }
    readonly Lan net;
    readonly TcpListener server;
    readonly UdpClient udp;
    readonly object sync=new object();
    volatile bool active=true;
    int inflight,served,sent;
    byte[] body;
    long expiry;
    public int WebPort {get; private set;}
    public int Served { get{return Volatile.Read(ref served);} }
    public int Sent { get{return Volatile.Read(ref sent);} }
    public volatile string LastError="";
    public Discovery(Lan lan,int port) {
        net=lan;
        server=new TcpListener(lan.IP,port);
        try {
            server.ExclusiveAddressUse=true;
            server.Start(12);
            WebPort=((IPEndPoint)server.LocalEndpoint).Port;
            udp=new UdpClient(new IPEndPoint(lan.IP,0));
            udp.EnableBroadcast=true;
            udp.Ttl=1;
            new Thread(Accept){IsBackground=true}.Start();
        } catch { Dispose();throw; }
    }
    public void Publish(Json room,int seconds) {
        byte[] data=Encoding.UTF8.GetBytes(Room.Encode(room));
        if(data.Length>128*1024)throw new InvalidDataException("房间信息过长");
        lock(sync) {
            body=data;expiry=Stopwatch.GetTimestamp()+(long)seconds*Stopwatch.Frequency;
        }
    }
    public void Pause() { lock(sync){body=null;expiry=0;} }
    byte[] Snapshot() {
        lock(sync) return active && Stopwatch.GetTimestamp()<expiry ? body:null;
    }
    public void Send() { SendTo(new IPEndPoint(net.Broadcast,BroadcastPort)); }
    internal void SendTo(IPEndPoint peer) {
        if(Snapshot()==null)return;
        var bytes=Beacon(WebPort);
        udp.Send(bytes,bytes.Length,peer);
        Interlocked.Increment(ref sent);
    }
    void Accept() {
        while(active) {
            try {
                TcpClient c=server.AcceptTcpClient();
                if(!net.Includes(((IPEndPoint)c.Client.RemoteEndPoint).Address)){c.Close();continue;}
                if(Interlocked.Increment(ref inflight)>8) {Interlocked.Decrement(ref inflight);c.Close();continue;}
                ThreadPool.QueueUserWorkItem(Serve,c);
            } catch(ObjectDisposedException){return;}
              catch(SocketException){if(!active)return;LastError="查询监听异常，请重新启动分享"; Thread.Sleep(200);}
        }
    }
    void Serve(object state) {
        try {
            using(var c=(TcpClient)state) {
                c.ReceiveTimeout=1250;c.SendTimeout=1250;
                using(var stream=c.GetStream()) {
                    var header=new byte[4096]; int n=0;string request="";
                    var watch=Stopwatch.StartNew();
                    while(n<header.Length && watch.ElapsedMilliseconds<1800) {
                        int read=stream.Read(header,n,header.Length-n);
                        if(read<=0)return;
                        n+=read;request=Encoding.ASCII.GetString(header,0,n);
                        if(request.Contains("\r\n\r\n"))break;
                    }
                    if(!request.Contains("\r\n\r\n"))return;
                    var reply=Snapshot();
                    string status="200 OK";
                    if(!Regex.IsMatch(request,@"\AGET / HTTP/1\.[01]\r\n")) {status="404 Not Found";reply=null;}
                    else if(reply==null)status="503 Service Unavailable";
                    byte[] bytes=reply??new byte[0];
                    byte[] hdr=Encoding.ASCII.GetBytes("HTTP/1.1 "+status+"\r\nContent-Type: application/json; charset=utf-8\r\nConnection: close\r\nCache-Control: no-store\r\nContent-Length: "+bytes.Length+"\r\n\r\n");
                    stream.Write(hdr,0,hdr.Length);
                    if(reply!=null){stream.Write(bytes,0,bytes.Length);Interlocked.Increment(ref served);}
                }
            }
        } catch(IOException) {} catch(SocketException){} catch(ObjectDisposedException){}
          finally {Interlocked.Decrement(ref inflight);}
    }
    public void Dispose() {
        active=false;Pause();
        if(server!=null)server.Stop();
        if(udp!=null)udp.Close();
    }
}

internal sealed class Host : IDisposable {
    readonly Lan net;
    readonly Discovery service;
    readonly Func<Session> session;
    readonly Func<int,Json> request;
    readonly Func<string> roomName;
    readonly Func<int,IPAddress,int> gameSocket;
    readonly Action<Discovery> advertise;
    readonly int period;
    internal int QueryPort {get{return service.WebPort;}}
    readonly ManualResetEvent done=new ManualResetEvent(false);
    volatile bool closing;
    public volatile string Status="正在检查本局房间";
    public string Counters {get{return "已发广播 "+service.Sent+" 次    ·    已返回资料 "+service.Served+" 次";}}
    public Host(Lan nic):this(nic,Discovery.Port,Session.Current,Room.Download,Session.ConfigName,Session.BfvPort,d=>d.Send(),3000) {}
    internal Host(Lan nic,int port,Func<Session> read,Func<int,Json> fetch,Func<string> cfg,Func<int,IPAddress,int> owner,Action<Discovery> send,int interval) {
        if(!nic.Private() && !(port==0 && IPAddress.IsLoopback(nic.IP)))throw new InvalidDataException("请选择私网网卡");
        net=nic; service=new Discovery(nic,port);
        session=read;request=fetch;roomName=cfg;gameSocket=owner;advertise=send;period=interval;
        new Thread(Run){IsBackground=true}.Start();
    }
    void Run() {
        int previous=0, revision=-1;
        Task<Json> pending=null;
        int requestId=0, requestRevision=-1;
        Json current=null;
        var clock=Stopwatch.StartNew();
        long renew=0,deadline=0,retry=0;
        try {
            while(!closing) {
                try {
                    var s=session();
                    if(s.Id!=previous||s.Revision!=revision){
                        previous=s.Id;revision=s.Revision;current=null;service.Pause();renew=retry=0;
                        if(pending!=null)requestId=-1;
                    }
                    if((!s.Online&&!s.Recheck)||s.Id<=0)throw new InvalidDataException(s.Phase);
                    if(s.Proxy)throw new InvalidDataException("本局开启了中继，请关闭代理后重新主持");
                    if(pending!=null&&pending.IsCompleted) {
                        Task<Json> finished=pending;
                        pending=null;
                        if(s.Id==requestId&&s.Revision==requestRevision) {
                            var details=finished.GetAwaiter().GetResult();
                            string expected=roomName();
                            if(expected=="")throw new InvalidDataException("请在 TONGA 中设置房间名称");
                            current=Room.Build(details,s.Id,expected,net.IP,service.WebPort);
                            renew=clock.ElapsedMilliseconds+24000;
                            deadline=renew+19000;
                        }
                    }
                    if(current!=null&&clock.ElapsedMilliseconds>=deadline){current=null;service.Pause();}
                    if(pending==null&&clock.ElapsedMilliseconds>=retry&&(current==null||clock.ElapsedMilliseconds>=renew)) {
                        if(roomName()=="")throw new InvalidDataException("请在 TONGA 中设置房间名称");
                        int id=s.Id;
                        requestId=id;requestRevision=s.Revision;
                        pending=Task.Run(()=>request(id));
                        pending.ContinueWith(t=>{var ignored=t.Exception;},TaskContinuationOptions.OnlyOnFaulted);
                    }
                    if(current==null) {
                        if(pending!=null)Status=(s.Recheck?"重新核对本局 #":"正在核对官方房号 #")+s.Id;
                        done.WaitOne(Math.Min(250,period));
                        continue;
                    }
                    int gamePort=gameSocket((int)current["port"],net.IP);
                    if(gamePort!=MatchPlan.GamePort)throw new InvalidDataException("当前网卡未见 BFV 游戏 UDP 25200，已暂停");
                    current["port"]=gamePort;
                    if(closing)return;
                    service.Publish(current,7);
                    Status="分享中   #"+s.Id+"   ·   UDP "+gamePort+"   ·   "+current["name"]+"   ·   "+current["gameMode"];
                    try {advertise(service);} catch(SocketException){Status="分享中   #"+s.Id+"   ·   广播失败，仍可手动查房"; }
                    if(service.LastError!="")Status=service.LastError;
                } catch(Exception e) {
                    current=null;service.Pause();
                    Status=(e is WebException)?"官方详情暂时不可用，稍后自动重试":(e is InvalidDataException ? e.Message:"分享暂停，请核对日志、房间名和网卡");
                    if(e is WebException)retry=clock.ElapsedMilliseconds+8000;
                }
                done.WaitOne(period);
            }
        } finally {lock(done)done.Dispose();}
    }
    public void Dispose() {
        lock(done) {
            if(closing)return;
            closing=true;done.Set();service.Dispose();
        }
    }
}
}
