using System.Windows;
using System.Windows.Controls;
using ScrubberDesigner.Domain.Calculations;

namespace ScrubberDesigner.App;

public partial class Studio
{
    private record Example(string Name, string Basis, string Solute, double MW,
        double Gas, double Liquid, double Y, double X, double M, double T, double P,
        int Stages, double Reference, string Units)
    {
        public bool Strip => X > 0;
        public double Recovery(int n) =>
            Contact.Rate(Gas, Liquid, Y, X, n, Contact.Inverse("", M), Strip).Recovery;

        public (double Value, string Detail) Solve()
        {
            if (Strip)
                return (Kremser.RecoveryStripper(M * Gas / Liquid, Stages, X, 0, M).XOut,
                    "Kremser stripping, using the rounded molar flow ratio.");
            if (Solute == "Chloroform")
                return (Kremser.NStagesAbsorber(Liquid / Gas / M, Y, 1e-5, 0, M),
                    "Kremser absorption. The graphical and analytical estimates both round up to five stages.");
            double previous = 0;
            for (int n = 1; n <= 100; n++)
            {
                double current = Recovery(n);
                if (current >= .92)
                    return (n, $"Recovery at {n-1} stages  {previous:P3}\nRecovery at {n} stages  {current:P3}\nThe graph gives about 4.1 stages. Compare on a whole-stage basis.");
                previous = current;
            }
            throw new InvalidOperationException("Could not bracket the recovery target.");
        }

        public string Compare()
        {
            var (value, detail) = Solve();
            return $"Reference     {Reference:G6} {Units}\nCalculated    {value:G8} {Units}\nDifference    {value-Reference:G5} {Units}   ({(value-Reference)/Reference:P3})\n\n{detail}";
        }
    }

    private static readonly Example[] Cases =
    {
        new("Example 12-1  ·  Chloroform absorption",
            "Air and pure water • 100 to 10 ppm • rounded L/V = 133 • graphical reference",
            "Chloroform",119.38,1000,133000,.0001,0,105.6,298.15,2.0265,5,4.4,"ideal stages"),
        new("Example 12-2  ·  Ammonia stripping",
            "Clean air and wastewater • 80 °F • V/L = 1.43 • six stages • normalized liquid basis",
            "Ammonia",17.031,1.43,1,0,.001,1.414,299.8166666667,1.01325,6,7.45e-6,"liquid mole fraction"),
        new("Example 12-3  ·  Carbon dioxide absorption",
            "Nitrogen and pure water • 92% recovery • 1.5 × minimum solvent • scaled to 1 kmol/h gas",
            "Carbon dioxide",44.01,1,1.5*.092*(87.6/.1-1),.1,0,87.6,278.15,10.1325,5,5,"whole stages"),
        new("Problem 12.D19  ·  Chloroform stage count",
            "Example 12-1 feed • 10 ppm outlet • L/V = 133 • instructor’s manual reference",
            "Chloroform",119.38,1000,133000,.0001,0,105.6,298.15,2.0265,5,4.5,"ideal stages")
    };

    private void LoadCase(Example c)
    {
        feed = new()
        {
            new(){Chemical=c.Solute=="Carbon dioxide"?"Nitrogen":"Air",
                MW=c.Solute=="Carbon dioxide"?28.014:28.96,Gas=c.Gas*(1-c.Y)},
            new(){Chemical="Water",MW=18.015,Liquid=c.Liquid*(1-c.X)},
            new(){Chemical=c.Solute,MW=c.MW,Gas=c.Gas*c.Y,Liquid=c.Liquid*c.X,Transfer=true,Slope=c.M}
        };
        grid.ItemsSource=feed;
        method.SelectedIndex=c.Strip?1:0;
        fields["Pressure (bar abs)"].Text=c.P.ToString();
        fields["Temperature (K)"].Text=c.T.ToString();
        fields["Equilibrium stages"].Text=c.Stages.ToString();
        Title="Scrubber Designer • Study based on "+c.Name;
        tabs.SelectedIndex=0;
    }

    private void AddExamples()
    {
        var panel=new StackPanel{Margin=new Thickness(24),MaxWidth=820,HorizontalAlignment=HorizontalAlignment.Left};
        TextBlock Label(double size) {
            var label=new TextBlock{FontSize=size,TextWrapping=TextWrapping.Wrap,Margin=new Thickness(0,7,0,10)};
            panel.Children.Add(label);
            return label;
        }
        Label(21).Text="Wankat  •  Separation Process Engineering, 3rd edition";
        var select=new ComboBox{ItemsSource=Cases,DisplayMemberPath=nameof(Example.Name),Padding=new Thickness(8)};
        panel.Children.Add(select);
        var inputs=Label(15);
        var actions=new WrapPanel();
        panel.Children.Add(actions);
        var result=Label(17);
        Example Current() => (Example)select.SelectedItem;
        void Refresh() {
            var c=Current();
            inputs.Text=$"{c.Basis}\n\nGas {c.Gas:G7} kmol/h     Liquid {c.Liquid:G7} kmol/h     {c.T:F2} K     {c.P:G7} bar abs\nInlet y = {c.Y:G6}     Inlet x = {c.X:G6}     Equilibrium slope = {c.M:G6}";
            result.Text="";
            try {result.Text=c.Compare();} catch(Exception ex){result.Text=ex.Message;}
        }
        ButtonOn(actions,"Run benchmark",Refresh);
        ButtonOn(actions,"Open editable copy",()=>{
            var study=new Studio{Owner=this};
            study.LoadCase(Current());
            study.Show();
        });
        Label(14).Text="Benchmarks always use the original inputs. An editable copy rates whole stages with variable total flows, so results can differ slightly from dilute Kremser calculations. Hydraulic defaults are illustrative.";
        select.SelectionChanged+=(_,_)=>Refresh();
        select.SelectedIndex=0;
        Tab("Textbook Examples",new ScrollViewer{Content=panel});
    }

    private void CheckExamples()
    {
        var study=new Studio();
        foreach(var c in Cases){
            var value=c.Solve().Value;
            if(!double.IsFinite(value)||Math.Abs(value/c.Reference-1)>.04)
                throw new Exception(c.Name);
            study.LoadCase(c);
            if(!study.Run().Contains(c.Solute))throw new Exception("Feed failed: "+c.Name);
        }
        study.Close();
    }
}
