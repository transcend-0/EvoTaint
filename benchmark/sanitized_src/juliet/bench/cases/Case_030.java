package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import javax.servlet.http.*;


public class Case_030 
{
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        String[] dataArray = new String[5];
        dataArray[2] = data;
        (new Case_030b()).sinkStep_1(dataArray , request, response );
    }

    





    
    











    
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        String[] dataArray = new String[5];
        dataArray[2] = data;
        (new Case_030b()).sinkStep_2(dataArray , request, response );
    }

    




    





}
