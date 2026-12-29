using System.IO;
using System.IO.Compression;
using System.Text.Json;
using System.Windows;
using System.Windows.Controls;
using Microsoft.Win32;
using ScrubberDesigner.Domain.Calculations;
using ScrubberDesigner.Domain.Models;

namespace ScrubberDesigner.App;

public class FeedRow {
 public string Chemical{get;set;}="";
 public string CAS{get;set;}="";
 public double MW{get;set;}
 public double Gas{get;set;}
 public double Liquid{get;set;}
 public bool Transfer{get;set;}
 public string Table{get;set;}="";
 public bool Reactive{get;set;}
 public double HeatKJMol{get;set;}
 public double HenryPa{get;set;}
 public double Slope{get;set;}=1;
}
public partial class Studio:Window {
 readonly Controls.XyPlot graph=new();
 readonly DataGrid grid=new(){AutoGenerateColumns=true,CanUserAddRows=true,CanUserDeleteRows=true,MinHeight=175};
 readonly TextBox report=new(){IsReadOnly=true,AcceptsReturn=true,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Auto};
 readonly Dictionary<string,TextBox> fields=new();
 readonly ComboBox method=new(){Width=190};
 readonly TabControl tabs=new();
 readonly StackPanel diagram=new(){Margin=new Thickness(18)};
 readonly StackPanel spec=new();
 readonly List<string> library=new();
 readonly TextBox query=new(){Width=240};
 readonly ComboBox matches=new(){Width=370};
 List<FeedRow> feed=new(){
 new(){Chemical="Air",MW=28.96,Gas=999.9},
 new(){Chemical="Water",MW=18.015,Liquid=133000},
 new(){Chemical="Chloroform",MW=119.38,Gas=.1,Transfer=true,Slope=105.6}};
 void ButtonOn(Panel p,string title,Action action){
 var b=new Button{Content=title,Margin=new Thickness(4),Padding=new Thickness(10,6,10,6)};
 b.Click+=(_,_)=>{try{Commit();action();}catch(Exception ex){MessageBox.Show(this,ex.Message,"Check inputs");}};
 p.Children.Add(b);}
 void Commit(){if(!grid.CommitEdit(DataGridEditingUnit.Cell,true)||!grid.CommitEdit(DataGridEditingUnit.Row,true))throw new Exception("Correct the marked feed cells.");}
 void Field(string name,string value){
 var line=new WrapPanel{Margin=new Thickness(4)};
 line.Children.Add(new TextBlock{Text=name,Width=315,VerticalAlignment=VerticalAlignment.Center});
 var t=new TextBox{Text=value,Width=330};fields[name]=t;line.Children.Add(t);spec.Children.Add(line);}
 double Read(string name){if(!double.TryParse(fields[name].Text,out var d)||!double.IsFinite(d))throw new Exception("Check "+name);return d;}
 void Tab(string label,UIElement child)=>tabs.Items.Add(new TabItem{Header=label,Content=child,Padding=new Thickness(15,8,15,8)});
 public Studio(){
 Title="Scrubber Designer  •  Design workspace";Width=1140;Height=760;
 var frame=new DockPanel{Margin=new Thickness(16)};Content=frame;
 var bar=new WrapPanel();DockPanel.SetDock(bar,Dock.Top);frame.Children.Add(bar);
 frame.Children.Add(tabs);
 ButtonOn(bar,"Open",()=>FileCase(false));ButtonOn(bar,"Save",()=>FileCase(true));
 method.Items.Add("Absorber");method.Items.Add("Stripper");method.Items.Add("Absorber + stripper");method.SelectedIndex=0;
 ButtonOn(bar,"Export report",()=>{
 report.Text=Run();
 var d=new SaveFileDialog{Filter="Text report|*.txt"};
 if(d.ShowDialog()==true)File.WriteAllText(d.FileName,report.Text);
 });bar.Children.Add(method);
 ButtonOn(bar,"Calculate",()=>{report.Clear();report.Text=Run();tabs.SelectedItem=results;});
 var page=new DockPanel();
 var top=new StackPanel();DockPanel.SetDock(top,Dock.Top);page.Children.Add(top);
 top.Children.Add(new TextBlock{Text="Component rates in kmol/h     •     Check Transfer for the solute. Slope is y* / x at operating conditions.",Margin=new Thickness(5,12,5,12)});
 var find=new WrapPanel();top.Children.Add(find);
 find.Children.Add(new TextBlock{Text="Name, CAS or formula   "});find.Children.Add(query);find.Children.Add(matches);
 using var data=typeof(Studio).Assembly.GetManifestResourceStream("library.gz");
 if(data!=null){using var reader=new StreamReader(new GZipStream(data,CompressionMode.Decompress));while(reader.ReadLine() is string s)library.Add(s);}
 query.TextChanged+=(_,_)=>{var q=query.Text.Trim();matches.ItemsSource=library.Where(s=>s.Contains(q,StringComparison.OrdinalIgnoreCase)).Take(80).ToList();matches.SelectedIndex=0;};
 ButtonOn(find,"Add",()=>{if(matches.SelectedItem is not string line)return;var a=line.Split('\t');feed.Add(new(){Chemical=a[0],CAS=a[1],MW=double.Parse(a[3],System.Globalization.CultureInfo.InvariantCulture)});grid.Items.Refresh();});
 top.Children.Add(new TextBlock{Text="Select a row and press Delete to remove it. Catalog selection supplies identity and MW only.",Margin=new Thickness(5)});
 grid.ItemsSource=feed;page.Children.Add(grid);
 Tab("Feed",page);Tab("Settings",new ScrollViewer{Content=spec});
 AddExamples();
 Field("Equilibrium stages","5");Field("Pressure (bar abs)","2.0265");Field("Temperature (K)","298.15");
 spec.Children.Add(new TextBlock{Text="Use a slope, Henry pressure in Pa at the specified temperature, or an equilibrium table.\nTable format is x,y pairs separated by semicolons, starting at 0,0. Tables take precedence."});
 Field("Liquid density (kg/m³)","997");
 Field("Fraction of flood","0.7");
 Field("Tray efficiency","0.5");
 Field("Tray spacing (m)","0.61");
 Field("Tray capacity factor (m/s)","0.09");
 Field("Active area fraction","0.85");
 Field("Pressure loss (Pa/tray)","500");
 Field("Packing HETP (m)","0.55");
 Field("Packing factor","40");
 Field("Liquid viscosity (Pa s)","0.001");
 Field("Liquid Cp (kJ/kg/K)","4.18");
 Field("Utility water rise (K)","10");
 spec.Children.Add(new TextBlock{Text="Reactive mode requires measured apparent x,y data for the exact solvent formulation. Use one premixed solvent row.",TextWrapping=TextWrapping.Wrap});
 Field("Data source / formulation","");
 Field("Solvent row name","");
 Field("Data temperature (K)","");
 Field("Data pressure (bar abs)","");
 spec.Children.Add(new TextBlock{Text="Loop only • clean sweep gas, specified stripper equilibrium slope at regeneration conditions. Liquid solute rate is the initial guess."});
 Field("Sweep gas (kmol/h)","2600");
 Field("Stripper stages","5");
 Field("Stripper slope","105.6");
 Tab("Flowsheet",new ScrollViewer{Content=diagram});
 Tab("Profiles",graph);
 results=new TabItem{Header="Report",Content=report};tabs.Items.Add(results);
 }
 readonly TabItem results;
 record Project(List<FeedRow> Feed,int Mode,Dictionary<string,string> Settings);
 void FileCase(bool save){
 if(save){var d=new SaveFileDialog{Filter="Design|*.json"};if(d.ShowDialog()==true)File.WriteAllText(d.FileName,JsonSerializer.Serialize(new Project(feed,method.SelectedIndex,fields.ToDictionary(k=>k.Key,k=>k.Value.Text))));}
 else{var d=new OpenFileDialog{Filter="Design|*.json"};if(d.ShowDialog()!=true)return;
 var p=JsonSerializer.Deserialize<Project>(File.ReadAllText(d.FileName))!;
 if(p?.Feed==null||p.Settings==null)throw new Exception("Choose a workspace file.");
 grid.ItemsSource=feed=p.Feed;method.SelectedIndex=p.Mode;
 foreach(var e in p.Settings)if(fields.ContainsKey(e.Key))fields[e.Key].Text=e.Value;report.Clear();tabs.SelectedIndex=0;}}
 public string Run(){
 diagram.Children.Clear();
 graph.SetData(new List<Controls.XyPlot.Series>(),"Gas composition","Stage","y");
 if(method.SelectedIndex<0)throw new Exception("Select an operating mode.");
 var feed=this.feed;
 var g=feed.Sum(r=>r.Gas);var l=feed.Sum(r=>r.Liquid);var n=Read("Equilibrium stages");
 if(!(g>0&&l>0&&n>=1&&n<=500&&n==Math.Truncate(n))||feed.Any(r=>r.MW<=0||r.Gas<0||r.Liquid<0||!double.IsFinite(r.MW+r.Gas+r.Liquid)||string.IsNullOrWhiteSpace(r.Chemical))||feed.Select(r=>r.Chemical.ToUpperInvariant()).Distinct().Count()!=feed.Count)throw new Exception("Check names, flows, MW and whole stages.");
 var active=feed.Where(x=>x.Transfer).ToArray();
 if(active.Length==0)throw new Exception("Check Transfer for at least one component.");
 if(active.Length>1&&(active.Sum(x=>x.Gas)/g>.01||active.Sum(x=>x.Liquid)/l>.01))throw new Exception("Multiple independent solutes require dilute feeds (at most 1% total per phase).");
 double p=Read("Pressure (bar abs)")*1e5;
 if(p<=0||Read("Temperature (K)")<=0)throw new Exception("Check operating conditions.");
 var lines=new List<string>{ $"Gas {g:G7} kmol/h   Liquid {l:G7} kmol/h   {n} stages",active.Length>1?"Independent dilute solutes • check outlet dilution":"Single solute • invariant carrier and solvent"};
 lines.Insert(0,$"{method.Text} • {Read("Temperature (K)")} K • {p/1e5} bar abs");
 Circuit? circuit=null;
 if(method.SelectedIndex==2){
 if(active.Length!=1||active[0].Reactive)throw new Exception("Loop requires one physical solute.");
 var row=active[0];
 var ns=Read("Stripper stages");
 if(ns!=Math.Truncate(ns)||ns<1||ns>500)throw new Exception("Check stripper stages.");
 circuit=Circuit.Solve(g,row.Gas,l-row.Liquid,row.Liquid,(int)n,Contact.Inverse(row.Table,row.HenryPa>0?row.HenryPa/p:row.Slope),Read("Sweep gas (kmol/h)"),(int)ns,Read("Stripper slope"));
 feed=JsonSerializer.Deserialize<List<FeedRow>>(JsonSerializer.Serialize(feed))!;
 active=feed.Where(x=>x.Transfer).ToArray();
 active[0].Liquid=circuit.Lean;
 l=feed.Sum(x=>x.Liquid);
 lines.Add($"Closed loop • {circuit.Iterations} iterations • net solute error {circuit.Error:G6} kmol/h • inlet summary above uses initial guess");
 lines.Add($"Solute kmol/h • lean {circuit.Lean:G8} • rich {circuit.Rich:G8} • stripper offgas {circuit.Stripper.YOut*circuit.Stripper.GasOutKmolH:G8}");
 lines.Add($"Stripper outlet y {circuit.Stripper.YOut:G7} • stripping recovery {circuit.Stripper.Recovery:P4}");
 lines.Add("Hydraulics and heat refer to absorber only. Stage sensitivity holds lean loading fixed.");
 }
 var curves=new List<Controls.XyPlot.Series>();
 var colors=new[]{System.Windows.Media.Brushes.Teal,System.Windows.Media.Brushes.OrangeRed,System.Windows.Media.Brushes.SlateBlue};
 double gasSum=0,liquidSum=0;
 var heat=new double[(int)n];
 foreach(var r in active){
 if(!double.IsFinite(r.HenryPa)||r.HenryPa<0|| (method.SelectedIndex==1?r.Liquid:r.Gas)<=0)throw new Exception("Check feed and Henry pressure for "+r.Chemical);
 if(r.Reactive){
 var solvent=fields["Solvent row name"].Text.Trim();
 var source=fields["Data source / formulation"].Text.Trim();
 if(active.Length!=1||string.IsNullOrWhiteSpace(r.Table)||string.IsNullOrWhiteSpace(source)||feed.Count(f=>!f.Transfer&&f.Liquid>0)!=1||!feed.Any(f=>!f.Transfer&&f.Liquid>0&&f.Chemical.Equals(solvent,StringComparison.OrdinalIgnoreCase))||Read("Data temperature (K)")!=Read("Temperature (K)")||Read("Data pressure (bar abs)")!=Read("Pressure (bar abs)"))throw new Exception("Reactive mode needs one solute, matching solvent name, measured table, source, temperature and pressure.");
 var end=r.Table.Split(';',StringSplitOptions.RemoveEmptyEntries).Last().Split(',');
 if(r.Liquid/l>double.Parse(end[0],System.Globalization.CultureInfo.InvariantCulture))throw new Exception("Liquid inlet exceeds measured loading.");
 lines.Add($"Apparent equilibrium in {solvent} • {source} • user data, no kinetic or speciation model");
 }
 var result=Contact.Rate(g,l,r.Gas/g,r.Liquid/l,(int)n,Contact.Inverse(r.Table,r.HenryPa>0?r.HenryPa/p:r.Slope),method.SelectedIndex==1);
 gasSum+=result.YOut;liquidSum+=result.XOut;
 lines.Add($"\n{r.Chemical}   Recovery {result.Recovery:P4}   Gas outlet {result.YOut:G8}   Liquid outlet {result.XOut:G8}   Balance error {result.Metrics["residual"]:G4} kmol/h");
 var a=result.Profile;
 double previous=r.Liquid;
 for(int i=0;i<n;i++){
 double now=(l-r.Liquid)*a.X[i]/(1-a.X[i]);
 heat[i]-=(now-previous)*1000*r.HeatKJMol;
 previous=now;
 }
 lines.Add("Sensitivity • equilibrium stages and recovery");
 foreach(int count in new[]{(int)n-1,(int)n,(int)n+1}.Where(k=>k>=1&&k<=500)){
 try{
 var trial=Contact.Rate(g,l,r.Gas/g,r.Liquid/l,count,Contact.Inverse(r.Table,r.HenryPa>0?r.HenryPa/p:r.Slope),method.SelectedIndex==1);
 lines.Add($"{count} stages   {trial.Recovery:P5}");
 }catch(InvalidOperationException){lines.Add($"{count} stages   unavailable");}
 }
 curves.Add(new(){X=a.StageOrZ,Y=a.Y,Label=r.Chemical,Stroke=colors[curves.Count%3]});
 lines.Add("Stage      Gas y       Liquid x");
 for(int i=0;i<n;i++)lines.Add($"{i+1,5}   {a.Y[i],14:G8}   {a.X[i],14:G8}");
 }
 if(active.Length>1&&Math.Max(gasSum,liquidSum)>.01)throw new Exception("Outlet exceeds dilute multisolute limits.");
 var temp=Read("Temperature (K)");
 var mw=feed.Sum(x=>x.Gas*x.MW)/g;
 var density=p*mw/(8314.462618*temp);
 var rho=Read("Liquid density (kg/m³)");
 var flood=Read("Fraction of flood");
 var eff=Read("Tray efficiency");
 var spacing=Read("Tray spacing (m)");
 var cs=Read("Tray capacity factor (m/s)");
 var area=Read("Active area fraction");
 var trayDrop=Read("Pressure loss (Pa/tray)");
 var hetp=Read("Packing HETP (m)");
 var fp=Read("Packing factor");
 var mu=Read("Liquid viscosity (Pa s)");
 if(!(rho>density&&flood>0&&flood<1&&eff>0&&eff<=1&&spacing>0&&cs>0&&area>0&&area<=1&&trayDrop>0&&hetp>0&&fp>0&&mu>0))throw new Exception("Check hydraulic specifications.");
 var trays=Math.Ceiling(n/eff);
 var volume=g*8314.462618*temp/p/3600;
 var diameter=Math.Sqrt(4*volume/(Math.PI*area*flood*cs*Math.Sqrt((rho-density)/density)));
 var h=Hydraulics.Estimate(g,l,mw,feed.Sum(x=>x.Liquid*x.MW)/l,temp,p,new PackingSpec{HetpM=hetp,PackingFactorFp=fp},flood,n*hetp,null,null,rho,mu);
 lines.Add($"\nPreliminary alternatives at inlet loads • confirm peak traffic separately\nTrays {trays}   Diameter {diameter:F3} m   Active height {(trays-1)*spacing:F3} m   Loss {trays*trayDrop/1000:F3} kPa\nPacking diameter {h.DiameterM:F3} m   Bed {h.PackingHeightM:F3} m   Loss {h.TotalPressureDropPa/1000:F3} kPa   Flood {h.FloodFraction:P1}");
 var cp=Read("Liquid Cp (kJ/kg/K)");
 var dt=Read("Utility water rise (K)");
 if(cp<=0||dt<=0)throw new Exception("Check heat capacity and utility rise.");
 if(active.All(x=>double.IsFinite(x.HeatKJMol)&&x.HeatKJMol!=0)){
 double cumulative=0;
 lines.Add("\nUncoupled liquid-only estimate • constant inlet heat capacity flow • negative heat of solution is exothermic");
 for(int i=0;i<n;i++){
 cumulative+=heat[i];
 var t=temp+cumulative/(cp*feed.Sum(x=>x.Liquid*x.MW));
 lines.Add($"Stage {i+1}: adiabatic liquid {t:F4} K   heat released {heat[i]/3600:G6} kW");
 }
 lines.Add($"Isothermal heat removal (+) or addition (−) {cumulative/3600:G6} kW   Cooling water {Math.Max(0,cumulative)/(4.184*dt):G6} kg/h");
 }else lines.Add("Thermal estimate disabled. Enter signed HeatKJMol for every transferring component.");
 void Node(string msg,bool unit=false){
 diagram.Children.Add(new Border{Background=unit?System.Windows.Media.Brushes.Teal:System.Windows.Media.Brushes.WhiteSmoke,CornerRadius=new CornerRadius(6),Padding=new Thickness(14),Margin=new Thickness(3),Child=new TextBlock{Text=msg,FontSize=16,TextWrapping=TextWrapping.Wrap,TextAlignment=TextAlignment.Center,Foreground=unit?System.Windows.Media.Brushes.White:System.Windows.Media.Brushes.Black}});
 }
 Node($"Gas {g:G7} kmol/h  →    ↓    ←  Liquid {l:G7} kmol/h");
 Node($"{(method.SelectedIndex==1?"Stripper":"Absorber")}   •   {n} equilibrium stages",true);
 Node($"↑ Gas outlet ∑y = {gasSum:G7}     |     ↓ Liquid outlet ∑x = {liquidSum:G7}   (selected solutes)");
 if(circuit!=null){
 Node($"↓ Rich solvent carrying {circuit.Rich:G7} kmol/h solute");
 Node($"Stripper   •   {Read("Stripper stages")} stages   ←   {Read("Sweep gas (kmol/h)")} kmol/h sweep",true);
 Node($"↑ Offgas y = {circuit.Stripper.YOut:G7}     |     ↩ Lean solvent carrying {circuit.Lean:G7} kmol/h solute back to absorber");
 }
 lines.Add("\nInput record (original feed in kmol/h)");
 lines.Add(JsonSerializer.Serialize(new Project(this.feed,method.SelectedIndex,fields.ToDictionary(k=>k.Key,k=>k.Value.Text)),new JsonSerializerOptions{WriteIndented=true}));
 graph.SetData(curves,"Gas composition","Stage from top","Mole fraction");
 return string.Join(Environment.NewLine,lines);
 }
 public void Test(){CheckExamples();if(library.Count<70000||Run().Length==0)throw new Exception("Workspace failed");
 method.SelectedIndex=2;
 if(!Run().Contains("Closed loop"))throw new Exception("Circuit failed");}
}
