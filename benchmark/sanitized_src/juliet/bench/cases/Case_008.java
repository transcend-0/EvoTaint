package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import javax.servlet.http.*;

public class Case_008 
{
    

    public static boolean flag_2 = false;

    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        flag_2 = true;
        data = (new Case_008b()).sourceStep_2(request, response);

        String osCommand;
        if(System.getProperty("os.name").toLowerCase().indexOf("win") >= 0)
        {
            
            osCommand = "c:\\WINDOWS\\SYSTEM32\\cmd.exe /c dir ";
        }
        else
        {
            
            osCommand = "/bin/ls ";
        }

        
        Process process = Runtime.getRuntime().exec(osCommand + data);
        process.waitFor();

    }

    

    public static boolean flag_unused_3 = false;
    public static boolean flag_unused_4 = false;

    





    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        flag_unused_3 = false;
        data = (new Case_008b()).sourceStep_1(request, response);

        String osCommand;
        if(System.getProperty("os.name").toLowerCase().indexOf("win") >= 0)
        {
            
            osCommand = "c:\\WINDOWS\\SYSTEM32\\cmd.exe /c dir ";
        }
        else
        {
            
            osCommand = "/bin/ls ";
        }

        
        Process process = Runtime.getRuntime().exec(osCommand + data);
        process.waitFor();

    }

    
    
























    




    





}
