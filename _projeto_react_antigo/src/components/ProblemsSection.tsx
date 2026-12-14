import { motion } from "framer-motion";
import { useInView } from "framer-motion";
import { useRef } from "react";
import { TrendingDown, FolderOpen, FileCheck } from "lucide-react";

const ProblemsSection = () => {
  const ref = useRef(null);
  const isInView = useInView(ref, { once: true, margin: "-100px" });

  const solutions = [
    {
      icon: TrendingDown,
      title: "Redução de Impostos Legalmente",
      description:
        "Análise tributária personalizada para identificar oportunidades de economia fiscal dentro da lei.",
    },
    {
      icon: FolderOpen,
      title: "Organização Financeira",
      description:
        "Gestão completa das suas finanças empresariais com relatórios claros e insights estratégicos.",
    },
    {
      icon: FileCheck,
      title: "Regularização Simplificada",
      description:
        "Desburocratizamos processos complexos e mantemos sua empresa sempre em conformidade.",
    },
  ];

  return (
    <section className="section-padding bg-muted/30" ref={ref}>
      <div className="container-custom">
        <motion.div
          initial={{ opacity: 0, y: 30 }}
          animate={isInView ? { opacity: 1, y: 0 } : {}}
          transition={{ duration: 0.6 }}
          className="text-center mb-16"
        >
          <span className="inline-block px-4 py-2 bg-accent/10 text-accent rounded-full text-sm font-medium mb-4">
            Por que nos escolher
          </span>
          <h2 className="heading-section text-primary mb-4">
            Soluções para os Maiores Desafios
          </h2>
          <p className="text-body max-w-2xl mx-auto">
            Transformamos problemas contábeis complexos em processos simples e eficientes
          </p>
        </motion.div>

        <div className="grid md:grid-cols-3 gap-8">
          {solutions.map((solution, index) => (
            <motion.div
              key={solution.title}
              initial={{ opacity: 0, y: 30 }}
              animate={isInView ? { opacity: 1, y: 0 } : {}}
              transition={{ duration: 0.6, delay: index * 0.15 }}
              className="card-service group"
            >
              <div className="w-14 h-14 bg-accent/10 rounded-xl flex items-center justify-center mb-6 group-hover:bg-accent transition-colors duration-300">
                <solution.icon className="w-7 h-7 text-accent group-hover:text-accent-foreground transition-colors duration-300" />
              </div>
              <h3 className="text-xl font-semibold text-primary mb-3">
                {solution.title}
              </h3>
              <p className="text-muted-foreground leading-relaxed">
                {solution.description}
              </p>
            </motion.div>
          ))}
        </div>
      </div>
    </section>
  );
};

export default ProblemsSection;
