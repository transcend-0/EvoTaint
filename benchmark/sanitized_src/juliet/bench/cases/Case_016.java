package juliet.bench.cases;
import juliet.bench.BenchMocks;

import testcasesupport.*;

import java.io.*;
import javax.servlet.http.*;


public class Case_016 
{
    public void entry_beta(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = request.getParameter("name");

        (new Case_016b()).sinkStep_2(data , request, response);
    }

    




    
    public void entry_alpha(HttpServletRequest request, HttpServletResponse response) throws Throwable
    {
        String data;

        
        data = "foo";

        (new Case_016b()).sinkStep_1(data , request, response);
    }

    




    




}
