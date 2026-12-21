using System;
using System.Net;
using System.Net.Sockets;
using System.Threading.Tasks;
using System.Drawing;
using System.Windows.Forms;
using System.IO;
using System.Linq;
using System.Diagnostics;

namespace Longa {
internal class MainWindow:Form {
    static readonly Color ink=Color.FromArgb(17,43,60),teal=Color.FromArgb(0,103,94),
        light=Color.FromArgb(224,242,238), slate=Color.FromArgb(68,90,105);
    ComboBox cards=new ComboBox(),hosts=new ComboBox();
    TextBox number=new TextBox();
    Label state=new Label(),detail=new Label(),room=new Label(),log=new Label(),path=new Label(),hint=new Label();
    Button share=new Button(),copy=new Button(),listen=new Button(),check=new Button(),run=new Button(),link=new Button(),summary=new Button(),refreshCards=new Button();
    Timer timer=new Timer();
    bool busy,exiting,polling;
    string baseline="";
    long elapsed=0,lastPoll=-1000,failed=-1,started=-1;
    int listenTicks;
    Stopwatch clock=Stopwatch.StartNew();
    UdpClient receiver;
    Host host;
    HostTrace trace;
    bool hostSummary;
    Reporter reporter;
    Engine engine;
    readonly RouteHistory history=new RouteHistory();
    MatchPlan match;
    Lan Card{get{return cards.SelectedItem as Lan;}}
    T Place<T>(T c,int x,int y,int w,int h,string s) where T:Control {
        c.SetBounds(x,y,w,h);c.Text=s;Controls.Add(c);return c;
    }
    Label LabelAt(Label c,int x,int y,int w,int h,string s,bool bold=false){
        Place(c,x,y,w,h,s);c.UseMnemonic=false;c.ForeColor=bold?ink:slate;c.TextAlign=ContentAlignment.MiddleLeft;c.AutoEllipsis=true;
        if(bold)c.Font=new Font(Font,FontStyle.Bold);return c;
    }
    void ButtonAt(Button b,int x,int y,int w,int h,string t,bool primary=false){
        Place(b,x,y,w,h,t);b.FlatStyle=FlatStyle.Flat;b.FlatAppearance.BorderSize=0;
        b.BackColor=primary?teal:light;b.ForeColor=primary?Color.White:teal;b.Cursor=Cursors.Hand;
    }
    void Notice(string text){MessageBox.Show(this,text,"Longa / BFV",MessageBoxButtons.OK,MessageBoxIcon.Information);}
    void Copy(string s){try{Clipboard.SetText(s);}catch(Exception){Notice("剪贴板暂不可用。请手动复制 "+s);}}
    public MainWindow(){
        Text="Longa 0.2.4   /   BFV 私网跨子网版";
        ClientSize=new Size(764,686);Font=new Font("Microsoft YaHei UI",10);
        AutoScaleMode=AutoScaleMode.Dpi;FormBorderStyle=FormBorderStyle.FixedSingle;MaximizeBox=false;
        StartPosition=FormStartPosition.CenterScreen;ForeColor=ink;BackColor=Color.FromArgb(247,250,251);
        var head=LabelAt(new Label(),0,0,764,68,"     Longa   /   私网跨子网传输                                    0.2.4",true);
        head.BackColor=ink;head.ForeColor=Color.White;head.Font=new Font(Font.FontFamily,14,FontStyle.Bold);
        LabelAt(new Label(),24,81,98,32,"本机网卡",true);
        Place(cards,127,83,382,32,"");cards.DropDownStyle=ComboBoxStyle.DropDownList;
        ButtonAt(refreshCards,530,81,208,34,"刷新网卡");
        LabelAt(new Label(),24,127,530,27,"房主    /    使用原版 TONGA，关闭内置代理后主持游戏",true);
        var view=new Button();
        ButtonAt(view,563,120,175,36,"查看房主日志");
        view.Click+=delegate{
            if(trace==null){Notice("开启私网分享后生成房主日志。");return;}
            var current=trace;
            var window=new Form{Text="房主日志  /  按来源 IP 统计路由启用次数",Width=790,Height=500,Font=Font,StartPosition=FormStartPosition.CenterParent};
            var box=new TextBox{Multiline=true,ReadOnly=true,ScrollBars=ScrollBars.Vertical,Dock=DockStyle.Fill};
            var footer=new Label{Height=78,Dock=DockStyle.Bottom};
            window.Controls.Add(box);window.Controls.Add(footer);
            var update=new Timer{Interval=1000};
            Action draw=delegate{
                var content=current.Report;
                if(content!=box.Text){box.Text=content;box.SelectionStart=box.TextLength;box.ScrollToCaret();}
                footer.Text="  "+current.Summary+"\r\n  最近 300 行。未看到加载记录时，进图未确认。\r\n  "+(current.FileName??"文件写入不可用，仅保留窗口记录");
            };
            update.Tick+=delegate{draw();};window.FormClosed+=delegate{update.Dispose();};
            window.Show(this);draw();update.Start();
        };
        ButtonAt(share,24,164,178,39,"开启私网分享",true);
        LabelAt(room,214,162,331,41,"",true);room.BackColor=light;room.ForeColor=teal;
        ButtonAt(copy,563,164,175,39,"复制地址和房号");
        LabelAt(state,24,209,710,27,"开启分享后等待进图，看到房号再发给好友。");
        LabelAt(new Label(),24,252,703,30,"好友    /    先用原版进入 BFV 大厅，再以管理员身份运行此工具",true);
        LabelAt(new Label(),24,291,260,22,"房主内网 IP 或整行分享信息");
        LabelAt(new Label(),439,291,114,22,"本局房号");
        Place(hosts,24,322,246,30,"");hosts.MaxLength=64;
        ButtonAt(listen,283,317,140,38,"接收广播");
        Place(number,439,322,114,30,"");number.MaxLength=35;
        ButtonAt(check,568,317,170,38,"核对房间");
        LabelAt(detail,24,363,714,60,"");
        ButtonAt(run,24,428,245,43,"启用本局内网路由",true);
        ButtonAt(link,282,428,178,43,"复制房号链接");
        LabelAt(hint,476,426,262,48,"从原版列表加入同一房间。");
        LabelAt(path,24,486,714,56,"  内网路由未启用。房主不用启用。",true);path.ForeColor=teal;path.BackColor=light;
        LabelAt(new Label(),24,555,558,28,"联机记录    /    分享时显示房主收到的最新事件",true);
        ButtonAt(summary,586,552,152,34,"复制排查摘要");
        LabelAt(log,24,588,714,26,"等待加入");
        LabelAt(new Label(),24,623,712,56,"仅在可信私网使用。跨子网和 /32 请手填地址，需已有双向路由；房间邀请仍需联网。临时网卡接收本局登记 IP 流量，仅 BFV 游戏 UDP 改送房主。其他连接可能中断。");
        cards.SelectedIndexChanged+=delegate{Reset();hosts.Items.Clear();hosts.Text="";DetailUpdate();};
        hosts.TextChanged+=delegate{
            string addr,id;
            if(MatchPlan.SplitShare(hosts.Text,out addr,out id)){hosts.Text=addr;number.Text=id;}
            Reset();
        };number.TextChanged+=delegate{Reset();};
        share.Click+=delegate{ToggleShare();};copy.Click+=delegate{CopyRoom();};
        summary.Click+=delegate{
            try{
                Session s=null;
                try{s=Session.Current();}catch{if(trace==null)throw;}
                string report="Longa 0.2.4 私网跨子网版   "+DateTime.Now.ToString("yyyy-MM-dd HH:mm:ss")+"\r\n";
                if(hostSummary){
                    report+=trace.Summary+"\r\n"+(host==null?"":host.Counters+"\r\n")+trace.ShareReport;
                }else{
                    if(engine!=null){
                        if(s!=null)engine.Record.Observe(s);
                        engine.Record.Sample();
                    }
                    report+=history.Report(s);
                }
                Copy(report);summary.Text="已复制排查摘要";
            }catch(Exception){Notice("暂时无法读取 TONGA 日志。");}
        };
        listen.Click+=delegate{ToggleListen();};check.Click+=delegate{Lookup(false);};
        run.Click+=delegate{if(engine==null)Lookup(true);else StopEngine("已手动结束本局路由。");};
        link.Click+=delegate{if(match!=null&&engine!=null&&engine.Ready&&match.Routed()){Copy(match.Invite);hint.Text="已复制。按 Win + R 粘贴并回车。";}};
        refreshCards.Click+=delegate{RefreshCards();};
        RefreshCards();
        Enable();DetailUpdate();timer.Interval=250;timer.Tick+=delegate{Pulse();};timer.Start();
        FormClosing+=delegate{
            exiting=true;timer.Stop();EndListen();
            if(host!=null)host.Dispose();
            if(engine!=null){reporter.Send("stop");engine.Dispose();engine=null;}
        };
        FormClosed+=delegate{timer.Dispose();};
    }
    void RefreshCards(){
        if(host!=null||engine!=null||receiver!=null||busy)return;
        var prior=Card;
        try{
            var found=Lan.Cards();
            cards.Items.Clear();
            foreach(var c in found)cards.Items.Add(c);
            if(cards.Items.Count>0){
                int index=found.FindIndex(c=>prior!=null&&c.InterfaceName==prior.InterfaceName&&c.IP.Equals(prior.IP));
                cards.SelectedIndex=index>=0?index:0;
            }
            Reset();DetailUpdate();
        }catch(Exception){Notice("网卡枚举失败，请检查网络。");}
    }
    void Reset(){
        if(engine!=null||busy)return;
        match=null;
        detail.Text="手填房主私网地址与房号，支持已有路由的跨子网。广播仅限本子网。核对时需要连接官方目录。";
        Enable();
    }
    void Enable(){
        bool guest=host==null&&Card!=null&&!busy&&engine==null;
        cards.Enabled=host==null&&engine==null&&receiver==null&&!busy;
        refreshCards.Enabled=cards.Enabled;
        share.Enabled=Card!=null&&engine==null&&receiver==null&&!busy;
        share.Text=host==null?"开启私网分享":"停止分享";
        hosts.Enabled=number.Enabled=check.Enabled=guest&&receiver==null;
        listen.Enabled=guest&&Card.CanBroadcast;
        listen.Text=Card!=null&&!Card.CanBroadcast?"此网卡请手填":"接收广播";
        run.Enabled=engine!=null||guest&&receiver==null&&match!=null;
        run.Text=engine==null?"启用本局内网路由":"停止内网路由";
        if(engine==null)link.Enabled=false;
    }
    void ToggleShare(){
        if(host!=null){host.Dispose();host=null;state.Text="已停止私网分享。";}
        else{
            if(MessageBox.Show(this,"将在所选私网 IP 上用明文 HTTP 分享房号、房名、地图、模式、人数上限和是否有密码。所有能路由到此地址的私网设备都可能查询。普通子网也会广播查房地址，/31 和 /32 不发广播。房主日志保存来源 IP，复制排查摘要时自动隐藏。仅在可信私网开启，请限制 TCP/UDP 25000 和 UDP 25200 的访问来源。","房主分享",MessageBoxButtons.OKCancel)!=DialogResult.OK)return;
            try{host=new Host(Card);trace=host.Trace;hostSummary=true;match=null;}
            catch(Exception){Notice("无法监听 TCP 25000，请关闭旧版 Longa 的分享，并核对网卡。");}
        }
        Enable();DetailUpdate();
    }
    void CopyRoom(){
        if(host==null||!host.Status.StartsWith("分享中"))return;
        try{
            var s=Session.Current();
            if(s.Id<=0||!host.Status.StartsWith("分享中   #"+s.Id+" "))return;
            Copy(Card.IP+":25000  #"+s.Id);copy.Text="已复制";
        }catch(Exception){Notice("本局状态已更新，请稍后再试。");}
    }
    void DetailUpdate(){
        if(Card==null){room.Text="  未找到内网网卡";copy.Enabled=false;return;}
        room.Text="  "+Card.IP+":25000";
        copy.Enabled=false;
        try{
            var s=Session.Current();log.Text=s.Join;
            if(host!=null){
                state.Text=host.Status;log.Text=trace.Latest;
                detail.Text=trace.Summary+"\r\n"+host.Counters;
                if(s.Id>0&&host.Status.StartsWith("分享中   #"+s.Id+" ")){
                    room.Text+="   #"+s.Id;copy.Enabled=true;
                }
            }
        }catch(Exception){log.Text="暂时无法读取 TONGA 日志。";}
        if(!copy.Enabled)copy.Text="复制地址和房号";
    }
    void ToggleListen(){
        if(receiver!=null){EndListen();return;}
        if(Card==null||!Card.CanBroadcast){Notice("此网卡不支持广播，请手填房主地址和房号。");return;}
        try{
            receiver=GuestRoom.Listen(Discovery.BroadcastPort);listenTicks=40;hosts.Items.Clear();
            number.Text="";match=null;
            hosts.Text="";listen.Text="停止接收";detail.Text="正在接收同一网段的 BFV 广播…";Enable();
        }catch(Exception){detail.Text="UDP 42617 已被占用或不可用。直接手填房主地址和房号即可。";}
    }
    void EndListen(){
        if(receiver==null)return;
        receiver.Close();receiver=null;listen.Text="接收广播";
        detail.Text=hosts.Items.Count>0?"收到 "+hosts.Items.Count+" 个地址。请核对地址和房主给的房号。":"未收到广播。仍可手填房主地址和房号。";
        Enable();
    }
    async void Lookup(bool start){
        if(busy||host!=null||engine!=null)return;
        var prior=match;match=null;busy=true;Enable();
        try{
            hostSummary=false;
            var card=Card;var address=hosts.Text;var id=MatchPlan.ParseNumber(number.Text);
            if(start&&(!Support.IsAdmin()||!Support.Running()))throw new InvalidDataException("好友电脑先用原版启动 BFV 进入大厅，再右键以管理员身份运行 LongaLAN.exe。");
            detail.Text="正在向房主和官方目录核对房间信息…";
            var info=await Task.Run(()=>MatchPlan.Lookup(card,address,id));
            if(exiting)return;
            match=info;detail.Text="#"+info.Id+"    "+info.Title+"\r\n"+info.Map+"    ·    "+info.Mode+"    ·    游戏目标 "+info.HostIP+":"+info.Port;
            if(!start){new Reporter(info).Send("checked");return;}
            Support.Require(prior!=null&&prior.Same(info),"房间已更换，请重新核对。");
            var message="请和房主核对 #"+info.Id+"  "+info.Title+"\r\n\r\n登记地址 "+info.GameIP+":25200\r\n内网目标 "+info.HostIP+":25200\r\n\r\n仅为本局启动 sing-box 和临时网卡 LongaBFV。Windows 可能安装 Wintun 驱动。到该登记 IP 的其他连接也会经过此网卡并按原目标直出，已有连接可能中断。请先暂停游戏加速器或其他 VPN。仅在你有权管理的电脑和可信私网启用。\r\n\r\n会向该房主报告路由和加入阶段，并测试 UDP 25000 回包。继续启用本局内网路由？";
            if(MessageBox.Show(this,message,"确认本局临时路由",MessageBoxButtons.OKCancel,MessageBoxIcon.Information,MessageBoxDefaultButton.Button2)!=DialogResult.OK)return;
            detail.Text="正在复核本局及当前网卡…";
            var final=await Task.Run(()=>MatchPlan.Lookup(card,address,id));
            if(exiting)return;
            Support.Require(info.Same(final),"确认期间房间发生了变化，请重新核对。");
            var session=Session.Current();
            Support.Require(session.Id==0,"房主端不用启用路由。好友需先回到 BFV 大厅。");
            baseline=session.AttemptStamp;
            detail.Text="#"+info.Id+"    "+info.Title+"\r\n"+info.Map+"    ·    "+info.Mode+"    ·    游戏目标 "+info.HostIP+":"+info.Port;
            reporter=new Reporter(final);reporter.Send("start");
            var record=history.Begin(info.Id,session);
            try{engine=new Engine(info,record);}
            catch{reporter.Send("abort");record.Stop("路由启动失败。");throw;}
            started=clock.ElapsedMilliseconds;lastPoll=-10000;failed=-1;
            path.Text="  等待系统确认本局路由…";hint.Text="请等待上方房号对应的内网路由就绪。";
        }catch(Exception e){
            if(exiting)return;
            match=null;
            detail.Text=e is InvalidDataException?e.Message:e is WebException?Room.DirectoryError((WebException)e,MatchPlan.ParseNumber(number.Text)):
                e is FileNotFoundException?"缺少 engine 目录。请完整解压 0.2.4。":"操作失败。请检查网卡、游戏状态、管理员权限及完整安装包。";
        }finally{busy=false;if(!exiting)Enable();}
    }
    void StopEngine(string why){
        if(engine!=null){
            var old=engine;engine=null;
            if(old.Matched)reporter.Send("match");
            reporter.Send("stop");
            old.Record.Sample();old.Record.Stop(why);old.Dispose();
            why+="  "+(old.Matched?"曾匹配 BFV 内网规则。":old.SeenPort?"收到游戏端口流量，未记录到规则命中。":"未记录到 BFV 规则命中。");
        }
        match=null;link.Enabled=false;Enable();
        path.Text="  路由已停  ·  "+why;
        hint.Text="重试前重新核对房间并启用路由，等就绪后再加入。";
        try{if(Support.InterfaceIndex(MatchPlan.Tunnel)!=0)path.Text+="\r\n  系统尚未释放同名网卡。请等数秒后再启用。";}catch{}
    }
    async void Inspect(){
        if(engine==null||polling)return;
        var e=engine;var info=match;
        polling=true;
        try{
            if(!e.Alive){StopEngine(e.Problem!=""?e.Problem:"组件已退出。请检查临时网卡权限。");return;}
            if(!Support.Running()){StopEngine("BFV 已退出。");return;}
            var session=Session.Current();
            e.Record.Observe(session);
            reporter.Sample(e,session,info,baseline);
            var reason=info.StopReason(session,baseline);
            if(reason!=""){StopEngine(reason);return;}
            bool ready=e.Ready&&info.Routed();
            link.Enabled=ready;
            if(!ready){
                if(clock.ElapsedMilliseconds-started>15000)StopEngine("Windows 未确认本局路由，已停止。请检查权限和其他 VPN。");
                return;
            }
            reporter.Send("ready");e.Record.Ready();e.Record.Sample();
            if(!hint.Text.StartsWith("已复制"))hint.Text="优先从原版列表加入同一房间，或用房号链接。";
            path.Text=e.Matched?"  已匹配 BFV 游戏 UDP → "+info.HostIP+":25200。仍需双方实际进图确认。":
                e.SeenPort?"  已看到发往游戏端口的 UDP，尚未匹配 BFV 进程。":
                "  内网路由就绪。请从原版官方列表加入 #"+info.Id+"，等待 BFV 游戏 UDP。";
            if(e.Problem!="")path.Text+="\r\n  "+e.Problem;
            if(failed>=0)path.Text+="\r\n  房主查房暂时失联，持续 90 秒将停止。";
            if(clock.ElapsedMilliseconds-lastPoll<7000)return;
            lastPoll=clock.ElapsedMilliseconds;
            bool changed=false,ok=false;
            try{changed=!await Task.Run(()=>info.Current());ok=true;}catch(Exception){}
            if(exiting||e!=engine)return;
            if(changed){StopEngine("房主已换房。");return;}
            if(ok)failed=-1;
            else if(failed<0)failed=clock.ElapsedMilliseconds;
            else if(clock.ElapsedMilliseconds-failed>90000)StopEngine("房主分享已失联。");
        }catch(Exception){if(!exiting&&e==engine)StopEngine("无法确认路由。");}
        finally{polling=false;}
    }
    void Pulse(){
        if(receiver!=null){
            try{var addr=GuestRoom.Receive(receiver,Card);
                if(addr!=null&&hosts.Items.Count<24){
                    var val=addr+":25000";
                    if(!hosts.Items.Contains(val))hosts.Items.Add(val);
                    if(hosts.Text=="")hosts.Text=val;
                }
                if(--listenTicks<=0)EndListen();
            }catch(Exception){EndListen();}
        }
        if(++elapsed%6==0){DetailUpdate();Inspect();}
        if(elapsed%24==0)summary.Text="复制排查摘要";
    }
    [STAThread] public static int Main(string[] args){
        Application.EnableVisualStyles();Application.SetCompatibleTextRenderingDefault(false);
        using(var f=new MainWindow()){
            if(args.Length==1&&args[0]=="--preview"){
                f.timer.Stop();f.ShowInTaskbar=false;f.Opacity=0;f.StartPosition=FormStartPosition.Manual;f.Location=new Point(-30000,-30000);
                f.Show();
                f.hosts.Text="192.168.55.13:25000  #10010";
                if(f.number.Text!="10010"||f.hosts.Text!="192.168.55.13:25000")return 1;
                f.hosts.Text="";f.number.Text="";
                f.cards.Items.Clear();
                f.cards.Items.Add(new Lan(IPAddress.Parse("192.168.55.12"),IPAddress.Parse("255.255.255.0"),"Wi-Fi"));
                f.cards.SelectedIndex=0;f.log.Text="等待加入";f.Refresh();
                using(var b=new Bitmap(f.Width,f.Height)){
                    f.DrawToBitmap(b,new Rectangle(0,0,b.Width,b.Height));
                    b.Save(Path.GetFullPath(Path.Combine(AppDomain.CurrentDomain.BaseDirectory,"..","work","preview.png")));
                }
            }else Application.Run(f);
        }
        return 0;
    }
}
}
