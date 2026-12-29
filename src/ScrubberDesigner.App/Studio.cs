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
 public double HenryPa{get;set;}
 public double Slope{get;set;}=1;
}
public class Studio:Window {
 readonly Controls.XyPlot graph=new();
 readonly DataGrid grid=new(){AutoGenerateColumns=true,CanUserAddRows=true,CanUserDeleteRows=true,MinHeight=175};
 readonly TextBox report=new(){IsReadOnly=true,AcceptsReturn=true,VerticalScrollBarVisibility=ScrollBarVisibility.Auto,HorizontalScrollBarVisibility=ScrollBarVisibility.Auto};
 readonly Dictionary<string,TextBox> fields=new();
 readonly ComboBox method=new(){Width=190};
 readonly TabControl tabs=new();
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
 method.Items.Add("Absorber");method.Items.Add("Stripper");method.SelectedIndex=0;bar.Children.Add(method);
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
 Field("Equilibrium stages","5");Field("Pressure (bar abs)","2.0265");Field("Temperature (K)","298.15");
 spec.Children.Add(new TextBlock{Text="Use a slope, Henry pressure in Pa at the specified temperature, or an equilibrium table.\nTable format is x,y pairs separated by semicolons, starting at 0,0. Tables take precedence."});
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
 var g=feed.Sum(r=>r.Gas);var l=feed.Sum(r=>r.Liquid);var n=Read("Equilibrium stages");
 if(!(g>0&&l>0&&n>=1&&n<=500&&n==Math.Truncate(n))||feed.Any(r=>r.MW<=0||r.Gas<0||r.Liquid<0||!double.IsFinite(r.MW+r.Gas+r.Liquid)||string.IsNullOrWhiteSpace(r.Chemical))||feed.Select(r=>r.Chemical.ToUpperInvariant()).Distinct().Count()!=feed.Count)throw new Exception("Check names, flows, MW and whole stages.");
 var active=feed.Where(x=>x.Transfer).ToArray();
 if(active.Length==0)throw new Exception("Check Transfer for at least one component.");
 if(active.Length>1&&(active.Sum(x=>x.Gas)/g>.01||active.Sum(x=>x.Liquid)/l>.01))throw new Exception("Multiple independent solutes require dilute feeds (at most 1% total per phase).");
 double p=Read("Pressure (bar abs)")*1e5;
 if(p<=0||Read("Temperature (K)")<=0)throw new Exception("Check operating conditions.");
 var lines=new List<string>{ $"Gas {g:G7} kmol/h   Liquid {l:G7} kmol/h   {n} stages",active.Length>1?"Independent dilute solutes • check outlet dilution":"Single solute • invariant carrier and solvent"};
 var curves=new List<Controls.XyPlot.Series>();
 var colors=new[]{System.Windows.Media.Brushes.Teal,System.Windows.Media.Brushes.OrangeRed,System.Windows.Media.Brushes.SlateBlue};
 double gasSum=0,liquidSum=0;
 foreach(var r in active){
 if(!double.IsFinite(r.HenryPa)||r.HenryPa<0|| (method.SelectedIndex==0?r.Gas:r.Liquid)<=0)throw new Exception("Check feed and Henry pressure for "+r.Chemical);
 var result=Contact.Rate(g,l,r.Gas/g,r.Liquid/l,(int)n,Contact.Inverse(r.Table,r.HenryPa>0?r.HenryPa/p:r.Slope),method.SelectedIndex==1);
 gasSum+=result.YOut;liquidSum+=result.XOut;
 lines.Add($"\n{r.Chemical}   Recovery {result.Recovery:P4}   Gas outlet {result.YOut:G8}   Liquid outlet {result.XOut:G8}   Balance error {result.Metrics["residual"]:G4} kmol/h");
 var a=result.Profile;
 curves.Add(new(){X=a.StageOrZ,Y=a.Y,Label=r.Chemical,Stroke=colors[curves.Count%3]});
 lines.Add("Stage      Gas y       Liquid x");
 for(int i=0;i<n;i++)lines.Add($"{i+1,5}   {a.Y[i],14:G8}   {a.X[i],14:G8}");
 }
 if(active.Length>1&&Math.Max(gasSum,liquidSum)>.01)throw new Exception("Outlet exceeds dilute multisolute limits.");
 graph.SetData(curves,"Gas composition","Stage from top","Mole fraction");
 return string.Join(Environment.NewLine,lines);
 }
 public void Test(){if(library.Count<70000||Run().Length==0)throw new Exception("Workspace failed");}
}
